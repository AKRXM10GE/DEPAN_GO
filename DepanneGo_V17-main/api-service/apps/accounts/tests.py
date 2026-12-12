import os
import subprocess
import sys
import time
import uuid
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.test import APIClient, APIRequestFactory

from apps.depanneurs.models import DepanneurProfile
from apps.drivers.models import DriverProfile
from apps.events.broker import declare_topology
from apps.events.handlers import handle_event
from apps.events.models import ProcessedEvent
from apps.mechanics.models import MechanicProfile

from .keys import get_active_key_id
from .models import User
from .permissions import (
    IsAdmin,
    IsDepanneur,
    IsDriver,
    IsMechanic,
    IsOwnerOrAdmin,
)
from .stateless import validate_stateless_jwt


def _generate_rsa_keypair() -> tuple[str, str]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")
    pub_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    return priv_pem, pub_pem


def _sign_rs256_jwt(
    private_pem: str,
    *,
    user_id: uuid.UUID,
    role: str,
    email: str,
    full_name: str,
    phone: str = "",
    kid: str | None = None,
    algorithm: str = "RS256",
    secret_key: str | None = None,
) -> str:
    now = int(time.time())
    payload = {
        "token_type": "access",
        "sub": str(user_id),
        "user_id": str(user_id),
        "role": role,
        "email": email,
        "full_name": full_name,
        "phone": phone,
        "iss": settings.SIMPLE_JWT["ISSUER"],
        "aud": settings.SIMPLE_JWT["AUDIENCE"],
        "iat": now,
        "exp": now + 600,
        "jti": str(uuid.uuid4()),
    }
    key = secret_key if secret_key is not None else private_pem
    return jwt.encode(
        payload,
        key,
        algorithm=algorithm,
        headers={"kid": kid or get_active_key_id()},
    )


@override_settings(ALLOWED_HOSTS=["localhost", "127.0.0.1", "testserver"])
class ApiServiceJWTReplicaTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.priv_pem, self.pub_pem = _generate_rsa_keypair()

    def test_auth_endpoints_are_removed_and_private_key_not_held(self):
        from . import keys as keys_module

        self.assertFalse(hasattr(keys_module, "get_jwt_private_key"))
        for path in ("/api/v1/auth/login/", "/api/v1/auth/register/", "/api/v1/auth/me/"):
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_rs256_lazy_replica_creation_non_overwrite_and_inactive_rejection(self):
        user_id = uuid.uuid4()
        token = _sign_rs256_jwt(
            self.priv_pem,
            user_id=user_id,
            role=User.Role.DRIVER,
            email="lazy.driver@example.com",
            full_name="Lazy Driver",
            phone="+213555000999",
        )

        with patch.dict(
            os.environ,
            {
                "JWT_PUBLIC_KEY": self.pub_pem,
                "JWT_PUBLIC_KEY_PATH": "",
            },
        ):
            self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
            resp = self.client.get("/api/v1/drivers/me/")
            self.assertEqual(resp.status_code, status.HTTP_200_OK)

            replica = User.objects.get(id=user_id)
            self.assertEqual(replica.email, "lazy.driver@example.com")
            self.assertEqual(replica.role, User.Role.DRIVER)
            self.assertFalse(replica.has_usable_password())
            self.assertTrue(DriverProfile.objects.filter(user=replica).exists())

            # Update replica locally; a repeat request with old token claims must NOT overwrite it.
            replica.full_name = "Updated Replica Name"
            replica.save(update_fields=["full_name"])
            resp_again = self.client.get("/api/v1/drivers/me/")
            self.assertEqual(resp_again.status_code, status.HTTP_200_OK)
            replica.refresh_from_db()
            self.assertEqual(replica.full_name, "Updated Replica Name")

            # Deactivating local replica immediately rejects subsequent API calls.
            replica.is_active = False
            replica.save(update_fields=["is_active"])
            blocked = self.client.get("/api/v1/drivers/me/")
            self.assertEqual(blocked.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_hs256_tokens_are_strictly_rejected(self):
        user_id = uuid.uuid4()
        hs_token = _sign_rs256_jwt(
            self.priv_pem,
            user_id=user_id,
            role=User.Role.ADMIN,
            email="forged@example.com",
            full_name="Forged Admin",
            algorithm="HS256",
            secret_key=settings.SECRET_KEY,
        )

        with patch.dict(
            os.environ,
            {
                "JWT_PUBLIC_KEY": self.pub_pem,
                "JWT_PUBLIC_KEY_PATH": "",
            },
        ):
            self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {hs_token}")
            resp = self.client.get("/api/v1/drivers/me/")
            self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

            with self.assertRaises(AuthenticationFailed):
                validate_stateless_jwt(hs_token)

    def test_prod_settings_fail_fast_without_public_key(self):
        env = dict(os.environ)
        env["JWT_PUBLIC_KEY"] = ""
        env["JWT_PUBLIC_KEY_PATH"] = ""
        env["DJANGO_SETTINGS_MODULE"] = "config.settings.prod"
        env.setdefault("SECRET_KEY", "prod-test-secret")
        env.setdefault("DB_NAME", "api_db")
        env.setdefault("DB_USER", "postgres")
        env.setdefault("DB_PASSWORD", "postgres")

        result = subprocess.run(
            [sys.executable, "-c", "import django; django.setup()"],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("JWT_PUBLIC_KEY", result.stderr + result.stdout)


class UserSyncConsumerTests(TestCase):
    def test_user_registered_and_updated_events_sync_idempotently_and_reject_stale(self):
        user_id = uuid.uuid4()
        t1 = timezone.now()
        t0 = t1 - timedelta(minutes=5)
        t2 = t1 + timedelta(minutes=2)

        reg_event_id = str(uuid.uuid4())
        reg_payload = {
            "event_id": reg_event_id,
            "event_type": "user.registered",
            "occurred_at": t1.isoformat(),
            "user_id": str(user_id),
            "email": "Dep.Sync@Example.com",
            "full_name": "Sync Depanneur",
            "phone": "+213555777888",
            "role": User.Role.DEPANNEUR,
            "is_active": True,
            "avatar": None,
            "event_version": 2,
            "updated_at": t1.isoformat(),
        }

        self.assertTrue(handle_event("user.registered", reg_payload))
        user = User.objects.get(id=user_id)
        self.assertEqual(user.email, "dep.sync@example.com")
        self.assertFalse(user.has_usable_password())
        self.assertEqual(user.auth_event_version, 2)
        self.assertTrue(DepanneurProfile.objects.filter(user=user).exists())

        # Duplicate event_id is ignored idempotently.
        self.assertFalse(handle_event("user.registered", reg_payload))
        self.assertEqual(ProcessedEvent.objects.filter(event_id=reg_event_id).count(), 1)

        # Older version / timestamp event is ignored without overwriting newer fields.
        stale_payload = {
            **reg_payload,
            "event_id": str(uuid.uuid4()),
            "event_type": "user.updated",
            "full_name": "Stale Overwrite Name",
            "event_version": 1,
            "updated_at": t0.isoformat(),
        }
        self.assertTrue(handle_event("user.updated", stale_payload))
        user.refresh_from_db()
        self.assertEqual(user.full_name, "Sync Depanneur")
        self.assertEqual(user.auth_event_version, 2)

        # Newer event updates fields cleanly.
        fresh_payload = {
            **reg_payload,
            "event_id": str(uuid.uuid4()),
            "event_type": "user.updated",
            "full_name": "Fresh Depanneur",
            "phone": "+213666111222",
            "avatar": "avatars/dep.png",
            "event_version": 3,
            "updated_at": t2.isoformat(),
        }
        self.assertTrue(handle_event("user.updated", fresh_payload))
        user.refresh_from_db()
        self.assertEqual(user.full_name, "Fresh Depanneur")
        self.assertEqual(user.phone, "+213666111222")
        self.assertEqual(user.avatar.name, "avatars/dep.png")
        self.assertEqual(user.auth_event_version, 3)

    def test_broker_declares_api_users_queue_bindings(self):
        from unittest.mock import MagicMock

        channel = MagicMock()
        declare_topology(channel)
        channel.queue_declare.assert_any_call(
            queue=settings.RABBITMQ_API_QUEUE,
            durable=True,
            arguments={
                "x-dead-letter-exchange": settings.RABBITMQ_DLX_EXCHANGE,
                "x-dead-letter-routing-key": settings.RABBITMQ_DLQ_QUEUE,
            },
        )
        channel.queue_bind.assert_any_call(
            queue=settings.RABBITMQ_API_QUEUE,
            exchange=settings.RABBITMQ_EXCHANGE,
            routing_key="user.registered",
        )
        channel.queue_bind.assert_any_call(
            queue=settings.RABBITMQ_API_QUEUE,
            exchange=settings.RABBITMQ_EXCHANGE,
            routing_key="user.updated",
        )


class PermissionTests(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.driver = User.objects.create_user(
            email="d@example.com",
            full_name="Driver",
            role=User.Role.DRIVER,
        )
        self.depanneur = User.objects.create_user(
            email="dep@example.com",
            full_name="Depanneur",
            role=User.Role.DEPANNEUR,
        )
        self.mechanic = User.objects.create_user(
            email="m@example.com",
            full_name="Mechanic",
            role=User.Role.MECHANIC,
        )
        self.admin = User.objects.create_superuser(
            email="a@example.com",
            full_name="Admin",
        )

    def _req(self, user):
        req = self.factory.get("/")
        req.user = user
        return req

    def test_role_permissions(self):
        self.assertTrue(IsDriver().has_permission(self._req(self.driver), None))
        self.assertFalse(IsDriver().has_permission(self._req(self.mechanic), None))

        self.assertTrue(IsDepanneur().has_permission(self._req(self.depanneur), None))
        self.assertFalse(IsDepanneur().has_permission(self._req(self.driver), None))

        self.assertTrue(IsMechanic().has_permission(self._req(self.mechanic), None))
        self.assertFalse(IsMechanic().has_permission(self._req(self.depanneur), None))

        self.assertTrue(IsAdmin().has_permission(self._req(self.admin), None))
        self.assertFalse(IsAdmin().has_permission(self._req(self.driver), None))

    def test_is_owner_or_admin_permission(self):
        perm = IsOwnerOrAdmin()
        owned_obj = SimpleNamespace(user=self.driver)

        self.assertTrue(
            perm.has_object_permission(self._req(self.driver), None, owned_obj)
        )
        self.assertTrue(
            perm.has_object_permission(self._req(self.driver), None, self.driver)
        )
        self.assertFalse(
            perm.has_object_permission(self._req(self.mechanic), None, owned_obj)
        )
        self.assertTrue(
            perm.has_object_permission(self._req(self.admin), None, owned_obj)
        )

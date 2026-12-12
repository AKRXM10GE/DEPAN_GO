import os
import tempfile
import time
import uuid
from datetime import timedelta
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import jwt
from django.conf import settings
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APIRequestFactory

from apps.events.handlers import process_domain_event
from apps.events.models import OutboxEvent, ProcessedEvent

from .keys import get_active_key_id, get_jwt_private_key, get_jwt_public_key
from .models import User
from .permissions import IsAdmin
from .stateless import validate_stateless_jwt


@override_settings(ALLOWED_HOSTS=["localhost", "127.0.0.1", "testserver"])
class AuthServiceAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.register_url = "/api/v1/auth/register/"
        self.login_url = "/api/v1/auth/login/"
        self.refresh_url = "/api/v1/auth/token/refresh/"
        self.logout_url = "/api/v1/auth/logout/"
        self.me_url = "/api/v1/auth/me/"
        self.jwks_url = "/api/v1/auth/.well-known/jwks.json"

    def _register_payload(self, **overrides):
        data = {
            "email": "driver@example.com",
            "password": "StrongPassword123!",
            "password_confirm": "StrongPassword123!",
            "full_name": "Karim Driver",
            "phone": "+213555000111",
            "role": User.Role.DRIVER,
        }
        data.update(overrides)
        return data

    def test_health_and_jwks_endpoints(self):
        health = self.client.get("/api/v1/health/")
        self.assertEqual(health.status_code, status.HTTP_200_OK)
        self.assertEqual(health.data["service"], "auth-service")

        jwks = self.client.get(self.jwks_url)
        self.assertEqual(jwks.status_code, status.HTTP_200_OK)
        self.assertIn("keys", jwks.data)
        self.assertGreaterEqual(len(jwks.data["keys"]), 1)
        jwk = jwks.data["keys"][0]
        self.assertEqual(jwk["kty"], "RSA")
        self.assertEqual(jwk["alg"], "RS256")
        self.assertEqual(jwk["kid"], get_active_key_id())
        self.assertNotIn("d", jwk)

    def test_public_registration_emits_outbox_user_registered_without_profiles(self):
        for role in (User.Role.DRIVER, User.Role.DEPANNEUR, User.Role.MECHANIC):
            email = f"{role.lower()}@example.com"
            with patch("apps.events.publisher.publish_to_rabbitmq"):
                with self.captureOnCommitCallbacks(execute=True):
                    response = self.client.post(
                        self.register_url,
                        self._register_payload(email=email, role=role),
                        format="json",
                    )
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
            self.assertIn("access", response.data)
            self.assertIn("refresh", response.data)
            self.assertEqual(response.data["user"]["role"], role)

            user = User.objects.get(email=email)
            self.assertTrue(user.check_password("StrongPassword123!"))

            outbox = OutboxEvent.objects.filter(
                routing_key="user.registered",
                payload__user_id=str(user.id),
            ).first()
            self.assertIsNotNone(outbox)
            self.assertEqual(outbox.payload["email"], email)
            self.assertEqual(outbox.payload["role"], role)
            self.assertNotIn("password", outbox.payload)

    def test_registration_rejects_admin_duplicate_and_weak_password(self):
        self.assertEqual(
            self.client.post(
                self.register_url,
                self._register_payload(email="admin@example.com", role=User.Role.ADMIN),
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        User.objects.create_user(
            email="driver@example.com",
            password="StrongPassword123!",
            full_name="Existing",
        )
        self.assertEqual(
            self.client.post(
                self.register_url,
                self._register_payload(email="Driver@Example.com"),
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.post(
                self.register_url,
                self._register_payload(email="x@example.com", password_confirm="Wrong!"),
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.post(
                self.register_url,
                self._register_payload(email="y@example.com", password="123", password_confirm="123"),
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_login_refresh_logout_me_and_user_updated_outbox(self):
        with patch("apps.events.publisher.publish_to_rabbitmq"):
            with self.captureOnCommitCallbacks(execute=True):
                reg = self.client.post(
                    self.register_url, self._register_payload(), format="json"
                )
        access = reg.data["access"]
        refresh = reg.data["refresh"]
        user_id = reg.data["user"]["id"]

        # Verify RS256 + kid + claims
        header = jwt.get_unverified_header(access)
        self.assertEqual(header["alg"], "RS256")
        self.assertEqual(header["kid"], get_active_key_id())
        decoded = validate_stateless_jwt(access)
        self.assertEqual(decoded["user_id"], user_id)
        self.assertEqual(decoded["role"], User.Role.DRIVER)
        self.assertEqual(decoded["email"], "driver@example.com")

        # Refresh rotation + blacklist
        refresh_resp = self.client.post(
            self.refresh_url, {"refresh": refresh}, format="json"
        )
        self.assertEqual(refresh_resp.status_code, status.HTTP_200_OK)
        self.assertNotEqual(refresh_resp.data["refresh"], refresh)
        self.assertEqual(
            self.client.post(self.refresh_url, {"refresh": refresh}, format="json").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # PATCH /me/ updates user and emits user.updated
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh_resp.data['access']}")
        with patch("apps.events.publisher.publish_to_rabbitmq"):
            with self.captureOnCommitCallbacks(execute=True):
                patch_resp = self.client.patch(
                    self.me_url,
                    {
                        "full_name": "Karim Updated",
                        "phone": "+213666999888",
                        "role": User.Role.ADMIN,
                    },
                    format="json",
                )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_resp.data["full_name"], "Karim Updated")
        self.assertEqual(patch_resp.data["role"], User.Role.DRIVER)
        upd_outbox = OutboxEvent.objects.get(routing_key="user.updated")
        self.assertEqual(upd_outbox.payload["full_name"], "Karim Updated")
        self.assertEqual(upd_outbox.payload["event_version"], 2)

        # Logout blacklists refresh
        logout_resp = self.client.post(
            self.logout_url, {"refresh": refresh_resp.data["refresh"]}, format="json"
        )
        self.assertEqual(logout_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.post(
                self.refresh_url, {"refresh": refresh_resp.data["refresh"]}, format="json"
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_hs256_token_rejected_on_auth_service(self):
        user = User.objects.create_user(
            email="hs@example.com",
            password="StrongPassword123!",
            full_name="HS User",
            role=User.Role.DRIVER,
        )
        now = int(time.time())
        hs_token = jwt.encode(
            {
                "token_type": "access",
                "sub": str(user.id),
                "user_id": str(user.id),
                "role": User.Role.DRIVER,
                "email": user.email,
                "full_name": user.full_name,
                "phone": "",
                "iss": settings.SIMPLE_JWT["ISSUER"],
                "aud": settings.SIMPLE_JWT["AUDIENCE"],
                "iat": now,
                "exp": now + 600,
                "jti": "hs-jti",
            },
            settings.SECRET_KEY,
            algorithm="HS256",
            headers={"kid": get_active_key_id()},
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {hs_token}")
        self.assertEqual(self.client.get(self.me_url).status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_status_changed_event_deactivates_user_blocks_login_and_refresh(self):
        with patch("apps.events.publisher.publish_to_rabbitmq"):
            with self.captureOnCommitCallbacks(execute=True):
                reg = self.client.post(
                    self.register_url, self._register_payload(email="deact@example.com"), format="json"
                )
        refresh_tok = reg.data["refresh"]
        user_id = reg.data["user"]["id"]
        now = timezone.now()

        ev_id = str(uuid.uuid4())
        processed = process_domain_event(
            "user.status_changed",
            {
                "event_id": ev_id,
                "user_id": user_id,
                "is_active": False,
                "updated_at": now.isoformat(),
            },
        )
        self.assertTrue(processed)
        # Duplicate event_id ignored
        self.assertFalse(
            process_domain_event(
                "user.status_changed",
                {
                    "event_id": ev_id,
                    "user_id": user_id,
                    "is_active": True,
                    "updated_at": (now + timedelta(seconds=5)).isoformat(),
                },
            )
        )
        # Stale/older event ignored
        self.assertTrue(
            process_domain_event(
                "user.status_changed",
                {
                    "event_id": str(uuid.uuid4()),
                    "user_id": user_id,
                    "is_active": True,
                    "updated_at": (now - timedelta(minutes=5)).isoformat(),
                },
            )
        )

        user = User.objects.get(id=user_id)
        self.assertFalse(user.is_active)

        # Login & refresh both rejected
        self.assertEqual(
            self.client.post(
                self.login_url,
                {"email": "deact@example.com", "password": "StrongPassword123!"},
                format="json",
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.post(
                self.refresh_url,
                {"refresh": refresh_tok},
                format="json",
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_create_initial_admin_command_is_idempotent(self):
        out = StringIO()
        with patch("apps.events.publisher.publish_to_rabbitmq"):
            call_command(
                "create_initial_admin",
                email="initadmin@example.com",
                password="StrongPassword123!",
                full_name="Initial Admin",
                stdout=out,
            )
            call_command(
                "create_initial_admin",
                email="initadmin@example.com",
                password="StrongPassword123!",
                full_name="Initial Admin",
                stdout=out,
            )
        self.assertEqual(User.objects.filter(email="initadmin@example.com").count(), 1)
        admin = User.objects.get(email="initadmin@example.com")
        self.assertEqual(admin.role, User.Role.ADMIN)
        self.assertTrue(admin.is_superuser)
        self.assertEqual(
            OutboxEvent.objects.filter(
                routing_key="user.registered",
                payload__user_id=str(admin.id),
            ).count(),
            1,
        )

    def test_health_reports_consumer_heartbeat_and_supervision_restarts(self):
        from apps.events.consumer import record_consumer_heartbeat, supervise_auth_consumer

        record_consumer_heartbeat(status="connected", messages_processed=4, restarts=1)
        health = self.client.get("/api/v1/health/")
        self.assertEqual(health.status_code, status.HTTP_200_OK)
        self.assertEqual(health.data["database"], "ok")
        self.assertTrue(health.data["consumer"]["connected"])
        self.assertEqual(health.data["consumer"]["messages_processed"], 4)

        with (
            patch("apps.events.consumer.consume_auth_events", side_effect=RuntimeError("RabbitMQ reset")),
            patch("apps.events.consumer.time.sleep") as mock_sleep,
        ):
            supervise_auth_consumer(max_cycles=2)
        self.assertEqual(mock_sleep.call_count, 1)
        health_after = self.client.get("/api/v1/health/")
        self.assertEqual(health_after.data["consumer"]["status"], "reconnecting")
        self.assertEqual(health_after.data["consumer"]["restarts"], 2)

    def test_consul_registration_payload_retries_and_deregister(self):
        import urllib.error
        from unittest.mock import MagicMock
        from apps.events.consul_support import (
            build_consul_registration,
            deregister_from_consul,
            register_in_consul,
        )

        with patch.dict(
            os.environ,
            {
                "CONSUL_HTTP_ADDR": "http://consul:8500",
                "INSTANCE_ID": "auth-vm2",
                "SERVICE_ADDRESS": "192.168.56.12",
                "SERVICE_PORT": "8000",
            },
        ):
            reg = build_consul_registration()
            self.assertEqual(reg["ID"], "auth-service-auth-vm2")
            self.assertEqual(reg["Address"], "192.168.56.12")
            self.assertEqual(reg["Port"], 8000)
            self.assertEqual(reg["Check"]["HTTP"], "http://192.168.56.12:8000/api/v1/health/")
            self.assertIn("traefik.enable=true", reg["Tags"])

            ok_resp = MagicMock(status=200)
            ok_resp.__enter__.return_value = ok_resp
            with (
                patch(
                    "apps.events.consul_support.urllib.request.urlopen",
                    side_effect=[urllib.error.URLError("booting"), ok_resp, ok_resp],
                ) as mock_open,
                patch("apps.events.consul_support.time.sleep"),
            ):
                sid = register_in_consul(max_attempts=3, retry_delay=0.01)
                self.assertEqual(sid, "auth-service-auth-vm2")
                deregister_from_consul(sid)
                self.assertEqual(mock_open.call_count, 3)

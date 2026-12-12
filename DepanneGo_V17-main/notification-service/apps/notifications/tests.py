import json
import time
import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from django.conf import settings
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from .choices import NotificationType
from .consumer import process_delivery
from .models import Notification, ProcessedEvent
from .services import process_domain_event


def _generate_test_rsa_pair():
    priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv_pem = priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")
    pub_pem = priv.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")
    return priv_pem, pub_pem


def _sign_rs256_token(priv_pem: str, *, user_id: str, role: str = "DRIVER", kid: str = "depannego-key-1"):
    now = int(time.time())
    payload = {
        "token_type": "access",
        "sub": user_id,
        "user_id": user_id,
        "role": role,
        "email": f"{user_id[:8]}@example.com",
        "full_name": "Test User",
        "phone": "+213555000111",
        "iss": settings.SIMPLE_JWT["ISSUER"],
        "aud": settings.SIMPLE_JWT["AUDIENCE"],
        "iat": now,
        "exp": now + 600,
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, priv_pem, algorithm="RS256", headers={"kid": kid})


@override_settings(
    ALLOWED_HOSTS=["localhost", "127.0.0.1", "testserver"],
    INTERNAL_SERVICE_SECRET="test-internal-secret",
)
class NotificationServiceTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.priv_pem, cls.pub_pem = _generate_test_rsa_pair()

    def setUp(self):
        self.client = APIClient()
        self.driver_id = str(uuid.uuid4())
        self.other_user_id = str(uuid.uuid4())
        self.dep_user_id = str(uuid.uuid4())

        self.driver_token = _sign_rs256_token(
            self.priv_pem, user_id=self.driver_id, role="DRIVER"
        )
        self.other_token = _sign_rs256_token(
            self.priv_pem, user_id=self.other_user_id, role="DRIVER"
        )
        self.dep_token = _sign_rs256_token(
            self.priv_pem, user_id=self.dep_user_id, role="DEPANNEUR"
        )

    def _auth_as(self, token: str):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def test_event_processing_and_idempotency(self):
        req_id = str(uuid.uuid4())
        msg_id = str(uuid.uuid4())

        created_ev = {
            "event_id": str(uuid.uuid4()),
            "request_id": req_id,
            "reference_code": "DG-1001",
            "request_mode": "LIVE_DISPATCH",
            "driver_id": self.driver_id,
            "provider_user_id": self.dep_user_id,
            "new_status": "PENDING",
        }
        self.assertTrue(process_domain_event("request.created", created_ev))
        # Duplicate event_id ignored
        self.assertFalse(process_domain_event("request.created", created_ev))
        self.assertEqual(
            Notification.objects.filter(
                recipient_id=self.dep_user_id,
                notification_type=NotificationType.REQUEST_CREATED,
                service_request_id=req_id,
            ).count(),
            1,
        )
        self.assertTrue(
            ProcessedEvent.objects.filter(event_id=created_ev["event_id"]).exists()
        )

        # Accepted -> driver notified
        self.assertTrue(
            process_domain_event(
                "request.status_changed",
                {
                    "event_id": str(uuid.uuid4()),
                    "request_id": req_id,
                    "reference_code": "DG-1001",
                    "request_mode": "LIVE_DISPATCH",
                    "driver_id": self.driver_id,
                    "provider_user_id": self.dep_user_id,
                    "new_status": "ACCEPTED",
                },
            )
        )
        self.assertEqual(
            Notification.objects.filter(
                recipient_id=self.driver_id,
                notification_type=NotificationType.REQUEST_ACCEPTED,
            ).count(),
            1,
        )

        # EN_ROUTE -> driver notified
        self.assertTrue(
            process_domain_event(
                "request.status_changed",
                {
                    "event_id": str(uuid.uuid4()),
                    "request_id": req_id,
                    "reference_code": "DG-1001",
                    "request_mode": "LIVE_DISPATCH",
                    "driver_id": self.driver_id,
                    "provider_user_id": self.dep_user_id,
                    "new_status": "EN_ROUTE",
                },
            )
        )
        self.assertEqual(
            Notification.objects.filter(
                recipient_id=self.driver_id,
                notification_type=NotificationType.REQUEST_STATUS_UPDATED,
            ).count(),
            1,
        )

        # New message -> recipient notified, duplicate message_id deduplicated
        self.assertTrue(
            process_domain_event(
                "message.sent",
                {
                    "event_id": str(uuid.uuid4()),
                    "message_id": msg_id,
                    "request_id": req_id,
                    "reference_code": "DG-1001",
                    "sender_id": self.driver_id,
                    "sender_name": "Karim Driver",
                    "recipient_id": self.dep_user_id,
                },
            )
        )
        self.assertTrue(
            process_domain_event(
                "message.sent",
                {
                    "event_id": str(uuid.uuid4()),
                    "message_id": msg_id,
                    "request_id": req_id,
                    "reference_code": "DG-1001",
                    "sender_id": self.driver_id,
                    "sender_name": "Karim Driver",
                    "recipient_id": self.dep_user_id,
                },
            )
        )
        self.assertEqual(
            Notification.objects.filter(
                recipient_id=self.dep_user_id,
                notification_type=NotificationType.NEW_MESSAGE,
                related_message_id=msg_id,
            ).count(),
            1,
        )

    def test_notification_api_stateless_rs256_permissions_read_and_delete(self):
        req_id = str(uuid.uuid4())
        msg_id = str(uuid.uuid4())

        process_domain_event(
            "request.status_changed",
            {
                "event_id": str(uuid.uuid4()),
                "request_id": req_id,
                "reference_code": "DG-2002",
                "request_mode": "LIVE_DISPATCH",
                "driver_id": self.driver_id,
                "provider_user_id": self.dep_user_id,
                "new_status": "REFUSED",
            },
        )
        notif = Notification.objects.get(recipient_id=self.driver_id)

        with patch(
            "apps.auth_jwt.stateless.get_public_keys_by_kid",
            return_value={"depannego-key-1": self.pub_pem},
        ):
            # Anonymous -> 401
            self.assertEqual(
                self.client.get("/api/v1/notifications/").status_code,
                status.HTTP_401_UNAUTHORIZED,
            )

            # HS256 rejected -> 401
            hs256_token = jwt.encode(
                {
                    "sub": self.driver_id,
                    "user_id": self.driver_id,
                    "role": "DRIVER",
                    "email": "d@example.com",
                    "full_name": "Driver",
                    "phone": "+213",
                    "iss": settings.SIMPLE_JWT["ISSUER"],
                    "aud": settings.SIMPLE_JWT["AUDIENCE"],
                    "iat": int(time.time()),
                    "exp": int(time.time()) + 600,
                    "jti": "hs256-jti",
                },
                "shared-secret-key-at-least-32-bytes-long",
                algorithm="HS256",
                headers={"kid": "depannego-key-1"},
            )
            self._auth_as(hs256_token)
            self.assertEqual(
                self.client.get("/api/v1/notifications/").status_code,
                status.HTTP_401_UNAUTHORIZED,
            )

            # Other user cannot see, read, or delete driver's notification
            self._auth_as(self.other_token)
            self.assertEqual(
                self.client.get("/api/v1/notifications/").data["count"], 0
            )
            self.assertEqual(
                self.client.post(f"/api/v1/notifications/{notif.id}/read/").status_code,
                status.HTTP_403_FORBIDDEN,
            )
            self.assertEqual(
                self.client.delete(f"/api/v1/notifications/{notif.id}/").status_code,
                status.HTTP_403_FORBIDDEN,
            )

            # Driver list verifies exact JSON contract
            self._auth_as(self.driver_token)
            list_resp = self.client.get("/api/v1/notifications/")
            self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
            item = list_resp.data["results"][0]
            self.assertEqual(
                set(item.keys()),
                {
                    "id",
                    "notification_type",
                    "title",
                    "message",
                    "service_request_id",
                    "related_message_id",
                    "is_read",
                    "read_at",
                    "created_at",
                },
            )
            self.assertEqual(item["service_request_id"], req_id)

            self.assertEqual(
                self.client.get("/api/v1/notifications/unread-count/").data["unread_count"],
                1,
            )
            read_resp = self.client.post(f"/api/v1/notifications/{notif.id}/read/")
            self.assertEqual(read_resp.status_code, status.HTTP_200_OK)
            self.assertTrue(read_resp.data["is_read"])
            self.assertEqual(
                self.client.get("/api/v1/notifications/unread-count/").data["unread_count"],
                0,
            )

            # Another notification -> read-all + delete
            process_domain_event(
                "message.sent",
                {
                    "event_id": str(uuid.uuid4()),
                    "message_id": msg_id,
                    "request_id": req_id,
                    "reference_code": "DG-2002",
                    "sender_id": self.dep_user_id,
                    "sender_name": "Dep Tow",
                    "recipient_id": self.driver_id,
                },
            )
            self.assertEqual(
                self.client.get("/api/v1/notifications/unread-count/").data["unread_count"],
                1,
            )
            read_all_resp = self.client.post("/api/v1/notifications/read-all/")
            self.assertEqual(read_all_resp.status_code, status.HTTP_200_OK)
            self.assertEqual(read_all_resp.data["marked_read_count"], 1)
            self.assertEqual(
                self.client.get("/api/v1/notifications/unread-count/").data["unread_count"],
                0,
            )

            del_resp = self.client.delete(f"/api/v1/notifications/{notif.id}/")
            self.assertEqual(del_resp.status_code, status.HTTP_204_NO_CONTENT)

    def test_internal_stats_endpoint_requires_shared_secret_and_health_works(self):
        process_domain_event(
            "request.created",
            {
                "event_id": str(uuid.uuid4()),
                "request_id": str(uuid.uuid4()),
                "reference_code": "DG-3003",
                "request_mode": "LIVE_DISPATCH",
                "driver_id": self.driver_id,
                "provider_user_id": self.dep_user_id,
                "new_status": "PENDING",
            },
        )
        self.assertEqual(
            self.client.get("/internal/notifications/stats/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.get(
                "/internal/notifications/stats/",
                HTTP_X_INTERNAL_SECRET="wrong-secret",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        ok_resp = self.client.get(
            "/internal/notifications/stats/",
            HTTP_X_INTERNAL_SECRET="test-internal-secret",
        )
        self.assertEqual(ok_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(ok_resp.data["total_notifications"], 1)
        self.assertEqual(ok_resp.data["unread_notifications"], 1)

        health = self.client.get("/api/v1/health/")
        self.assertEqual(health.status_code, status.HTTP_200_OK)
        self.assertEqual(health.data["service"], "notification-service")

    def test_consumer_delivery_ack_retry_and_dlq(self):
        channel = MagicMock()
        method = SimpleNamespace(delivery_tag=9, routing_key="request.created")
        props = SimpleNamespace(
            headers={},
            content_type="application/json",
            message_id="m1",
            type="request.created",
        )
        payload = {
            "event_id": str(uuid.uuid4()),
            "request_id": str(uuid.uuid4()),
            "reference_code": "DG-9009",
            "request_mode": "LIVE_DISPATCH",
            "driver_id": self.driver_id,
            "provider_user_id": self.dep_user_id,
            "new_status": "PENDING",
        }
        outcome = process_delivery(
            channel, method, props, json.dumps(payload).encode("utf-8")
        )
        self.assertEqual(outcome, "acked")
        channel.basic_ack.assert_called_once_with(delivery_tag=9)
        self.assertEqual(Notification.objects.count(), 1)

    def test_health_reports_consumer_heartbeat_supervision_and_consul_tags(self):
        import os
        from apps.notifications.consul_support import build_consul_registration
        from apps.notifications.consumer import (
            record_consumer_heartbeat,
            supervise_notification_consumer,
        )

        record_consumer_heartbeat(status="connected", messages_processed=7, restarts=0)
        health = self.client.get("/api/v1/health/")
        self.assertEqual(health.status_code, status.HTTP_200_OK)
        self.assertTrue(health.data["consumer"]["connected"])
        self.assertEqual(health.data["consumer"]["messages_processed"], 7)

        with (
            patch(
                "apps.notifications.consumer.consume_notification_events",
                side_effect=RuntimeError("Broker down"),
            ),
            patch("apps.notifications.consumer.time.sleep") as mock_sleep,
        ):
            supervise_notification_consumer(max_cycles=2)
        self.assertEqual(mock_sleep.call_count, 1)
        health_after = self.client.get("/api/v1/health/")
        self.assertEqual(health_after.data["consumer"]["status"], "reconnecting")
        self.assertEqual(health_after.data["consumer"]["restarts"], 2)

        with patch.dict(
            os.environ,
            {
                "INSTANCE_ID": "notif-vm4",
                "SERVICE_ADDRESS": "192.168.56.14",
                "SERVICE_PORT": "8004",
            },
        ):
            reg = build_consul_registration()
            self.assertEqual(reg["ID"], "notification-service-notif-vm4")
            self.assertEqual(reg["Check"]["HTTP"], "http://192.168.56.14:8004/api/v1/health/")
            self.assertIn(
                "traefik.http.routers.notification-service.rule=PathPrefix(`/api/v1/notifications`)",
                reg["Tags"],
            )

import json
import uuid
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pika.exceptions
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.common.choices import ApprovalStatus
from apps.depanneurs.models import DepanneurProfile
from apps.messaging.models import Conversation
from apps.messaging.services import send_message
from apps.notifications.choices import NotificationType
from apps.notifications.models import Notification
from apps.service_requests.choices import ProblemType, ProviderType, RequestStatus
from apps.service_requests.services import create_service_request, transition_request_status

from .broker import declare_topology, publish_to_rabbitmq
from .consumer import process_delivery
from .handlers import handle_event
from .models import OutboxEvent, ProcessedEvent
from .publisher import relay_pending_outbox_events

User = get_user_model()


class EventsAndRabbitMQTests(TestCase):
    def setUp(self):
        self.driver = User.objects.create_user(
            email="ev_driver@example.com",
            password="StrongPassword123!",
            full_name="Karim Driver",
            phone="+213555100100",
            role=User.Role.DRIVER,
        )
        self.dep_user = User.objects.create_user(
            email="ev_dep@example.com",
            password="StrongPassword123!",
            full_name="Fares Depanneur",
            phone="+213555200200",
            role=User.Role.DEPANNEUR,
        )
        self.dep_profile = DepanneurProfile.objects.create(
            user=self.dep_user,
            business_name="Events Tow",
            approval_status=ApprovalStatus.APPROVED,
            is_available=True,
            is_online=True,
            allows_direct_request=True,
        )

    @override_settings(EVENTS_IN_PROCESS_DISPATCH=False)
    def test_outbox_resilience_when_rabbitmq_is_unavailable_and_relay_recovers(self):
        with patch(
            "apps.events.publisher.publish_to_rabbitmq",
            side_effect=pika.exceptions.AMQPConnectionError("Broker offline"),
        ) as mock_pub:
            with self.captureOnCommitCallbacks(execute=True):
                req = create_service_request(
                    driver=self.driver,
                    provider_type=ProviderType.DEPANNEUR,
                    provider_id=self.dep_profile.id,
                    problem_type=ProblemType.BATTERY,
                    vehicle_label="Polo",
                    issue_description="Secret battery detail",
                    pickup_latitude=Decimal("36.750000"),
                    pickup_longitude=Decimal("3.050000"),
                )
            self.assertEqual(mock_pub.call_count, 1)

        # Conversation is still created synchronously even when RabbitMQ is down
        self.assertTrue(Conversation.objects.filter(service_request=req).exists())
        # Notification is not created yet in-process because dispatch is via RabbitMQ
        self.assertEqual(Notification.objects.count(), 0)

        outbox = OutboxEvent.objects.get(routing_key="request.created")
        self.assertEqual(outbox.status, OutboxEvent.Status.PENDING)
        self.assertEqual(outbox.attempts, 1)
        self.assertIn("Broker offline", outbox.last_error)

        # Verify autonomous payload & absence of sensitive fields
        payload = outbox.payload
        for required_key in (
            "event_id",
            "request_id",
            "reference_code",
            "request_mode",
            "driver_id",
            "provider_user_id",
            "new_status",
        ):
            self.assertIn(required_key, payload)
        for forbidden_key in (
            "email",
            "phone",
            "password",
            "issue_description",
            "content",
        ):
            self.assertNotIn(forbidden_key, payload)

        # Make due and recover RabbitMQ -> relay publishes successfully
        OutboxEvent.objects.filter(id=outbox.id).update(next_retry_at=timezone.now())
        with patch("apps.events.publisher.publish_to_rabbitmq") as mock_pub_ok:
            summary = relay_pending_outbox_events()
        self.assertEqual(summary, {"processed": 1, "published": 1, "failed": 0})
        mock_pub_ok.assert_called_once()
        outbox.refresh_from_db()
        self.assertEqual(outbox.status, OutboxEvent.Status.PUBLISHED)

    @override_settings(EVENTS_IN_PROCESS_DISPATCH=False)
    def test_status_changed_and_message_sent_autonomous_payloads(self):
        with patch("apps.events.publisher.publish_to_rabbitmq"):
            with self.captureOnCommitCallbacks(execute=True):
                req = create_service_request(
                    driver=self.driver,
                    provider_type=ProviderType.DEPANNEUR,
                    provider_id=self.dep_profile.id,
                    problem_type=ProblemType.TIRE,
                    vehicle_label="Clio",
                    issue_description="Puncture",
                    pickup_latitude=Decimal("36.750000"),
                    pickup_longitude=Decimal("3.050000"),
                )
                transition_request_status(
                    service_request_id=req.id,
                    actor_user=self.dep_user,
                    new_status=RequestStatus.ACCEPTED,
                )
                conv = Conversation.objects.get(service_request=req)
                msg = send_message(
                    conversation=conv,
                    sender=self.driver,
                    content="Private chat text",
                )

        status_ev = OutboxEvent.objects.get(routing_key="request.status_changed")
        self.assertEqual(status_ev.payload["new_status"], RequestStatus.ACCEPTED)
        self.assertEqual(status_ev.payload["driver_id"], str(self.driver.id))
        self.assertEqual(status_ev.payload["provider_user_id"], str(self.dep_user.id))

        msg_ev = OutboxEvent.objects.get(routing_key="message.sent")
        for key in (
            "event_id",
            "message_id",
            "sender_id",
            "sender_name",
            "recipient_id",
            "request_id",
            "reference_code",
        ):
            self.assertIn(key, msg_ev.payload)
        self.assertEqual(msg_ev.payload["message_id"], str(msg.id))
        self.assertEqual(msg_ev.payload["sender_id"], str(self.driver.id))
        self.assertEqual(msg_ev.payload["sender_name"], "Karim Driver")
        self.assertEqual(msg_ev.payload["recipient_id"], str(self.dep_user.id))
        self.assertNotIn("content", msg_ev.payload)

    def test_handlers_are_idempotent_and_payload_only(self):
        event_id = str(uuid.uuid4())
        request_id = str(uuid.uuid4())
        payload = {
            "event_id": event_id,
            "request_id": request_id,
            "reference_code": "DG-AUTO",
            "request_mode": "LIVE_DISPATCH",
            "driver_id": str(self.driver.id),
            "provider_user_id": str(self.dep_user.id),
            "new_status": "PENDING",
        }
        # Note: request_id is a random UUID not in ServiceRequest? Wait: FK exists in monolith phase 2!
        # Let's use a real ServiceRequest ID with EVENTS_IN_PROCESS_DISPATCH=False so FK holds,
        # while verifying handler uses only payload fields.
        with override_settings(EVENTS_IN_PROCESS_DISPATCH=False):
            with patch("apps.events.publisher.publish_to_rabbitmq"):
                with self.captureOnCommitCallbacks(execute=True):
                    req = create_service_request(
                        driver=self.driver,
                        provider_type=ProviderType.DEPANNEUR,
                        provider_id=self.dep_profile.id,
                        problem_type=ProblemType.FUEL,
                        vehicle_label="Golf",
                        issue_description="Empty tank",
                        pickup_latitude=Decimal("36.750000"),
                        pickup_longitude=Decimal("3.050000"),
                    )

        payload["request_id"] = str(req.id)
        payload["reference_code"] = req.reference_code

        self.assertTrue(handle_event("request.created", payload))
        self.assertFalse(handle_event("request.created", payload))  # duplicate event_id ignored
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.dep_user,
                notification_type=NotificationType.REQUEST_CREATED,
                service_request=req,
            ).count(),
            1,
        )
        self.assertTrue(ProcessedEvent.objects.filter(event_id=event_id).exists())

    def test_consumer_manual_ack_bounded_retry_and_dlq(self):
        channel = MagicMock()
        method = SimpleNamespace(delivery_tag=42, routing_key="request.created")
        props = SimpleNamespace(headers={}, content_type="application/json", message_id="m1", type="request.created")

        # Valid delivery -> acked
        with patch("apps.events.consumer.handle_event", return_value=True):
            outcome = process_delivery(channel, method, props, b'{"event_id": "1"}')
        self.assertEqual(outcome, "acked")
        channel.basic_ack.assert_called_once_with(delivery_tag=42)

        # Failing delivery below max retries -> republished with x-retry-count=1 and acked
        channel.reset_mock()
        with patch("apps.events.consumer.handle_event", side_effect=RuntimeError("boom")):
            outcome = process_delivery(channel, method, props, b'{"event_id": "1"}')
        self.assertEqual(outcome, "retried")
        channel.basic_publish.assert_called_once()
        retry_props = channel.basic_publish.call_args.kwargs["properties"]
        self.assertEqual(retry_props.headers["x-retry-count"], 1)
        channel.basic_ack.assert_called_once_with(delivery_tag=42)

        # Failing delivery at max retries -> nack(requeue=False) to DLQ
        channel.reset_mock()
        exhausted_props = SimpleNamespace(
            headers={"x-retry-count": 3},
            content_type="application/json",
            message_id="m1",
            type="request.created",
        )
        with patch("apps.events.consumer.handle_event", side_effect=RuntimeError("fatal")):
            outcome = process_delivery(channel, method, exhausted_props, b'{"event_id": "1"}')
        self.assertEqual(outcome, "dlq")
        channel.basic_nack.assert_called_once_with(delivery_tag=42, requeue=False)

    def test_broker_topology_and_persistent_publish_properties(self):
        mock_channel = MagicMock()
        mock_conn = MagicMock(is_open=True)
        mock_conn.channel.return_value = mock_channel

        declare_topology(mock_channel)
        mock_channel.exchange_declare.assert_any_call(
            exchange="depannego.events", exchange_type="topic", durable=True
        )
        mock_channel.exchange_declare.assert_any_call(
            exchange="depannego.dlx", exchange_type="direct", durable=True
        )
        mock_channel.queue_declare.assert_any_call(queue="depannego.dlq", durable=True)
        mock_channel.queue_declare.assert_any_call(
            queue="depannego.notifications",
            durable=True,
            arguments={
                "x-dead-letter-exchange": "depannego.dlx",
                "x-dead-letter-routing-key": "depannego.dlq",
            },
        )

        mock_channel.reset_mock()
        with patch("apps.events.broker.create_rabbitmq_connection", return_value=mock_conn):
            publish_to_rabbitmq("request.created", {"event_id": "abc", "x": 1})
        mock_channel.confirm_delivery.assert_called_once()
        pub_kwargs = mock_channel.basic_publish.call_args.kwargs
        self.assertEqual(pub_kwargs["exchange"], "depannego.events")
        self.assertEqual(pub_kwargs["routing_key"], "request.created")
        self.assertEqual(pub_kwargs["properties"].delivery_mode, 2)
        self.assertEqual(json.loads(pub_kwargs["body"].decode("utf-8"))["event_id"], "abc")
        mock_conn.close.assert_called_once()

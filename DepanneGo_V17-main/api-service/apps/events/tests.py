import json
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pika.exceptions
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from apps.common.choices import ApprovalStatus
from apps.depanneurs.models import DepanneurProfile
from apps.messaging.models import Conversation
from apps.messaging.services import send_message
from apps.service_requests.choices import ProblemType, ProviderType, RequestStatus
from apps.service_requests.services import create_service_request, transition_request_status

from .broker import declare_topology, publish_to_rabbitmq
from .consumer import process_delivery
from .models import OutboxEvent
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

        self.assertTrue(Conversation.objects.filter(service_request=req).exists())
        outbox = OutboxEvent.objects.get(routing_key="request.created")
        self.assertEqual(outbox.status, OutboxEvent.Status.PENDING)
        self.assertEqual(outbox.attempts, 1)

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

        OutboxEvent.objects.filter(id=outbox.id).update(next_retry_at=timezone.now())
        with patch("apps.events.publisher.publish_to_rabbitmq") as mock_pub_ok:
            summary = relay_pending_outbox_events()
        self.assertEqual(summary, {"processed": 1, "published": 1, "failed": 0})
        mock_pub_ok.assert_called_once()
        outbox.refresh_from_db()
        self.assertEqual(outbox.status, OutboxEvent.Status.PUBLISHED)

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

    def test_outbox_not_saved_on_rolled_back_transaction(self):
        with patch("apps.events.publisher.publish_to_rabbitmq") as mock_pub:
            with patch(
                "apps.service_requests.services.ensure_conversation_for_request",
                side_effect=RuntimeError("Simulated failure"),
            ):
                with self.assertRaises(RuntimeError):
                    create_service_request(
                        driver=self.driver,
                        provider_type=ProviderType.DEPANNEUR,
                        provider_id=self.dep_profile.id,
                        problem_type=ProblemType.FUEL,
                        vehicle_label="Polo",
                        issue_description="Out of fuel",
                        pickup_latitude=Decimal("36.750000"),
                        pickup_longitude=Decimal("3.050000"),
                    )
        self.assertEqual(OutboxEvent.objects.count(), 0)
        mock_pub.assert_not_called()

    def test_consumer_manual_ack_bounded_retry_and_dlq(self):
        channel = MagicMock()
        method = SimpleNamespace(delivery_tag=42, routing_key="request.created")
        props = SimpleNamespace(
            headers={},
            content_type="application/json",
            message_id="m1",
            type="request.created",
        )

        with patch("apps.events.consumer.handle_event", return_value=True):
            outcome = process_delivery(channel, method, props, b'{"event_id": "1"}')
        self.assertEqual(outcome, "acked")
        channel.basic_ack.assert_called_once_with(delivery_tag=42)

        channel.reset_mock()
        with patch("apps.events.consumer.handle_event", side_effect=RuntimeError("boom")):
            outcome = process_delivery(channel, method, props, b'{"event_id": "1"}')
        self.assertEqual(outcome, "retried")
        retry_props = channel.basic_publish.call_args.kwargs["properties"]
        self.assertEqual(retry_props.headers["x-retry-count"], 1)
        channel.basic_ack.assert_called_once_with(delivery_tag=42)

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

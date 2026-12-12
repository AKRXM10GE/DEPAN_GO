import json
import logging
import time

import pika
from django.conf import settings
from django.db import close_old_connections, connection
from django.utils import timezone

from .broker import create_rabbitmq_connection, declare_topology
from .models import ConsumerHeartbeat
from .services import process_domain_event

logger = logging.getLogger(__name__)
CONSUMER_NAME = "notification-consumer"
HEARTBEAT_STALE_SECONDS = 30


def record_consumer_heartbeat(
    *,
    status: str,
    messages_processed: int = 0,
    restarts: int = 0,
    last_error: str = "",
) -> None:
    try:
        if not connection.in_atomic_block:
            close_old_connections()
        ConsumerHeartbeat.objects.update_or_create(
            consumer_name=CONSUMER_NAME,
            defaults={
                "queue_name": settings.RABBITMQ_NOTIFICATION_QUEUE,
                "status": status,
                "messages_processed": messages_processed,
                "restarts": restarts,
                "last_error": (last_error or "")[:1000],
                "last_heartbeat_at": timezone.now(),
            },
        )
    except Exception as exc:
        logger.debug("Unable to persist notification consumer heartbeat: %s", exc)


def get_consumer_health_snapshot() -> dict:
    try:
        hb = ConsumerHeartbeat.objects.filter(consumer_name=CONSUMER_NAME).first()
    except Exception:
        return {
            "status": "unknown",
            "queue": settings.RABBITMQ_NOTIFICATION_QUEUE,
            "connected": False,
            "stale": True,
        }
    if hb is None:
        return {
            "status": "not_started",
            "queue": settings.RABBITMQ_NOTIFICATION_QUEUE,
            "connected": False,
            "stale": True,
        }
    age_seconds = (timezone.now() - hb.last_heartbeat_at).total_seconds()
    stale = age_seconds > HEARTBEAT_STALE_SECONDS
    return {
        "status": hb.status,
        "queue": hb.queue_name,
        "connected": hb.status == "connected" and not stale,
        "stale": stale,
        "messages_processed": hb.messages_processed,
        "restarts": hb.restarts,
        "last_error": hb.last_error,
        "last_heartbeat_at": hb.last_heartbeat_at.isoformat(),
    }


def process_delivery(channel, method, properties, body: bytes) -> str:
    headers = dict(getattr(properties, "headers", None) or {})
    retry_count = int(headers.get("x-retry-count", 0))
    max_retries = int(getattr(settings, "RABBITMQ_MAX_RETRIES", 3))

    try:
        payload = json.loads(body.decode("utf-8"))
        process_domain_event(method.routing_key, payload)
    except Exception as exc:
        logger.warning(
            "Failed processing event %s (attempt %s/%s): %s",
            method.routing_key,
            retry_count + 1,
            max_retries + 1,
            exc,
        )
        if retry_count < max_retries:
            next_headers = {**headers, "x-retry-count": retry_count + 1}
            retry_props = pika.BasicProperties(
                delivery_mode=2,
                content_type=getattr(properties, "content_type", None) or "application/json",
                message_id=getattr(properties, "message_id", None),
                type=getattr(properties, "type", None) or method.routing_key,
                headers=next_headers,
            )
            channel.basic_publish(
                exchange="",
                routing_key=settings.RABBITMQ_NOTIFICATION_QUEUE,
                body=body,
                properties=retry_props,
            )
            channel.basic_ack(delivery_tag=method.delivery_tag)
            return "retried"

        channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
        return "dlq"

    channel.basic_ack(delivery_tag=method.delivery_tag)
    return "acked"


def consume_notification_events(
    *,
    max_messages: int | None = None,
    restarts: int = 0,
    total_processed: int = 0,
) -> int:
    connection = create_rabbitmq_connection()
    processed = 0
    try:
        channel = connection.channel()
        declare_topology(channel)
        channel.basic_qos(prefetch_count=10)
        record_consumer_heartbeat(
            status="connected",
            messages_processed=total_processed,
            restarts=restarts,
        )

        if max_messages is not None:
            while processed < max_messages:
                method, properties, body = channel.basic_get(
                    queue=settings.RABBITMQ_NOTIFICATION_QUEUE,
                    auto_ack=False,
                )
                if method is None:
                    break
                process_delivery(channel, method, properties, body)
                processed += 1
            record_consumer_heartbeat(
                status="connected",
                messages_processed=total_processed + processed,
                restarts=restarts,
            )
            return processed

        def _callback(ch, method, properties, body):
            nonlocal processed
            process_delivery(ch, method, properties, body)
            processed += 1
            record_consumer_heartbeat(
                status="connected",
                messages_processed=total_processed + processed,
                restarts=restarts,
            )

        channel.basic_consume(
            queue=settings.RABBITMQ_NOTIFICATION_QUEUE,
            on_message_callback=_callback,
            auto_ack=False,
        )
        while connection.is_open:
            connection.process_data_events(time_limit=5)
            record_consumer_heartbeat(
                status="connected",
                messages_processed=total_processed + processed,
                restarts=restarts,
            )
    finally:
        if connection.is_open:
            connection.close()
    return processed


def supervise_notification_consumer(*, max_cycles: int | None = None) -> None:
    """Supervise the notification-service RabbitMQ consumer with automatic restarts."""
    restarts = 0
    total_processed = 0
    backoff_step = 0
    cycle = 0

    while max_cycles is None or cycle < max_cycles:
        cycle += 1
        try:
            record_consumer_heartbeat(
                status="starting",
                messages_processed=total_processed,
                restarts=restarts,
            )
            total_processed += consume_notification_events(
                restarts=restarts,
                total_processed=total_processed,
            )
            backoff_step = 0
        except KeyboardInterrupt:
            record_consumer_heartbeat(
                status="stopped",
                messages_processed=total_processed,
                restarts=restarts,
            )
            raise
        except Exception as exc:
            restarts += 1
            backoff_step += 1
            wait_seconds = min(15, 2 ** min(backoff_step, 4))
            logger.warning(
                "Notification consumer disconnected (%s); restarting in %ss (restart #%s).",
                exc,
                wait_seconds,
                restarts,
            )
            record_consumer_heartbeat(
                status="reconnecting",
                messages_processed=total_processed,
                restarts=restarts,
                last_error=str(exc),
            )
            if max_cycles is not None and cycle >= max_cycles:
                break
            time.sleep(wait_seconds)

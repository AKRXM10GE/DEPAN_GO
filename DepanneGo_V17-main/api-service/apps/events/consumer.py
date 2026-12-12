"""RabbitMQ consumer with manual ACK, bounded retries, DLQ routing, and supervision."""
import json
import logging
import time

import pika
from django.conf import settings
from django.db import close_old_connections, connection
from django.utils import timezone

from .broker import create_rabbitmq_connection, declare_topology
from .handlers import handle_event
from .models import ConsumerHeartbeat

logger = logging.getLogger(__name__)
CONSUMER_NAME = "api-consumer"
HEARTBEAT_STALE_SECONDS = 30


def record_consumer_heartbeat(
    *,
    status: str,
    messages_processed: int = 0,
    restarts: int = 0,
    last_error: str = "",
) -> None:
    queue_name = getattr(settings, "RABBITMQ_API_QUEUE", "depannego.api.users")
    try:
        if not connection.in_atomic_block:
            close_old_connections()
        ConsumerHeartbeat.objects.update_or_create(
            consumer_name=CONSUMER_NAME,
            defaults={
                "queue_name": queue_name,
                "status": status,
                "messages_processed": messages_processed,
                "restarts": restarts,
                "last_error": (last_error or "")[:1000],
                "last_heartbeat_at": timezone.now(),
            },
        )
    except Exception as exc:
        logger.debug("Unable to persist api consumer heartbeat: %s", exc)


def get_consumer_health_snapshot() -> dict:
    queue_name = getattr(settings, "RABBITMQ_API_QUEUE", "depannego.api.users")
    try:
        hb = ConsumerHeartbeat.objects.filter(consumer_name=CONSUMER_NAME).first()
    except Exception:
        return {
            "status": "unknown",
            "queue": queue_name,
            "connected": False,
            "stale": True,
        }
    if hb is None:
        return {
            "status": "not_started",
            "queue": queue_name,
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


def process_delivery(
    channel,
    method,
    properties,
    body: bytes,
    *,
    retry_queue: str | None = None,
) -> str:
    """Process one AMQP delivery with manual ack, bounded retry, and DLQ nack."""
    headers = dict(getattr(properties, "headers", None) or {})
    retry_count = int(headers.get("x-retry-count", 0))
    max_retries = int(getattr(settings, "RABBITMQ_MAX_RETRIES", 3))
    target_retry_queue = retry_queue or getattr(
        settings, "RABBITMQ_API_QUEUE", settings.RABBITMQ_NOTIFICATION_QUEUE
    )

    try:
        payload = json.loads(body.decode("utf-8"))
        handle_event(method.routing_key, payload)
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
                routing_key=target_retry_queue,
                body=body,
                properties=retry_props,
            )
            channel.basic_ack(delivery_tag=method.delivery_tag)
            return "retried"

        channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
        return "dlq"

    channel.basic_ack(delivery_tag=method.delivery_tag)
    return "acked"


def consume_events(
    *,
    queue_name: str | None = None,
    max_messages: int | None = None,
    restarts: int = 0,
    total_processed: int = 0,
) -> int:
    """Connect to RabbitMQ and consume events from the specified queue with manual ACK."""
    target_queue = queue_name or getattr(
        settings, "RABBITMQ_API_QUEUE", "depannego.api.users"
    )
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
                    queue=target_queue,
                    auto_ack=False,
                )
                if method is None:
                    break
                process_delivery(
                    channel,
                    method,
                    properties,
                    body,
                    retry_queue=target_queue,
                )
                processed += 1
            record_consumer_heartbeat(
                status="connected",
                messages_processed=total_processed + processed,
                restarts=restarts,
            )
            return processed

        def _callback(ch, method, properties, body):
            nonlocal processed
            process_delivery(
                ch,
                method,
                properties,
                body,
                retry_queue=target_queue,
            )
            processed += 1
            record_consumer_heartbeat(
                status="connected",
                messages_processed=total_processed + processed,
                restarts=restarts,
            )

        channel.basic_consume(
            queue=target_queue,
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


def consume_api_user_events(
    *,
    max_messages: int | None = None,
    restarts: int = 0,
    total_processed: int = 0,
) -> int:
    """Consume user lifecycle events on `depannego.api.users`."""
    return consume_events(
        queue_name=getattr(settings, "RABBITMQ_API_QUEUE", "depannego.api.users"),
        max_messages=max_messages,
        restarts=restarts,
        total_processed=total_processed,
    )


def consume_notification_events(*, max_messages: int | None = None) -> int:
    """Backward-compatible wrapper kept for explicit queue consumers."""
    return consume_events(
        queue_name=settings.RABBITMQ_NOTIFICATION_QUEUE,
        max_messages=max_messages,
    )


def supervise_api_user_consumer(*, max_cycles: int | None = None) -> None:
    """Supervise the api-service RabbitMQ consumer with automatic restarts."""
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
            total_processed += consume_api_user_events(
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
                "API consumer disconnected (%s); restarting in %ss (restart #%s).",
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

"""RabbitMQ consumer with manual ACK, bounded retries, and DLQ routing."""
import json
import logging

import pika
from django.conf import settings

from .broker import create_rabbitmq_connection, declare_topology
from .handlers import handle_event

logger = logging.getLogger(__name__)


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

        channel.basic_consume(
            queue=target_queue,
            on_message_callback=_callback,
            auto_ack=False,
        )
        channel.start_consuming()
    finally:
        if connection.is_open:
            connection.close()
    return processed


def consume_api_user_events(*, max_messages: int | None = None) -> int:
    """Consume user lifecycle events on `depannego.api.users`."""
    return consume_events(
        queue_name=getattr(settings, "RABBITMQ_API_QUEUE", "depannego.api.users"),
        max_messages=max_messages,
    )


def consume_notification_events(*, max_messages: int | None = None) -> int:
    """Backward-compatible wrapper kept for explicit queue consumers."""
    return consume_events(
        queue_name=settings.RABBITMQ_NOTIFICATION_QUEUE,
        max_messages=max_messages,
    )

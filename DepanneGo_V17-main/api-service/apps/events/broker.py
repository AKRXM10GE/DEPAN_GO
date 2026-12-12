"""RabbitMQ topology and low-level AMQP publishing helper using pika."""
import json

import pika
from django.conf import settings

NOTIFICATION_ROUTING_KEYS = (
    "request.created",
    "request.status_changed",
    "message.sent",
)
USER_SYNC_ROUTING_KEYS = (
    "user.registered",
    "user.updated",
)


def create_rabbitmq_connection():
    params = pika.URLParameters(settings.RABBITMQ_URL)
    params.socket_timeout = getattr(settings, "RABBITMQ_SOCKET_TIMEOUT", 3)
    params.blocked_connection_timeout = getattr(settings, "RABBITMQ_SOCKET_TIMEOUT", 3)
    params.heartbeat = 30
    return pika.BlockingConnection(params)


def declare_topology(channel):
    exchange = settings.RABBITMQ_EXCHANGE
    dlx_exchange = settings.RABBITMQ_DLX_EXCHANGE
    dlq_queue = settings.RABBITMQ_DLQ_QUEUE
    notif_queue = settings.RABBITMQ_NOTIFICATION_QUEUE
    api_queue = getattr(settings, "RABBITMQ_API_QUEUE", "depannego.api.users")

    channel.exchange_declare(
        exchange=exchange,
        exchange_type="topic",
        durable=True,
    )
    channel.exchange_declare(
        exchange=dlx_exchange,
        exchange_type="direct",
        durable=True,
    )
    channel.queue_declare(queue=dlq_queue, durable=True)
    channel.queue_bind(
        queue=dlq_queue,
        exchange=dlx_exchange,
        routing_key=dlq_queue,
    )

    dlq_args = {
        "x-dead-letter-exchange": dlx_exchange,
        "x-dead-letter-routing-key": dlq_queue,
    }
    channel.queue_declare(queue=notif_queue, durable=True, arguments=dlq_args)
    for key in NOTIFICATION_ROUTING_KEYS:
        channel.queue_bind(queue=notif_queue, exchange=exchange, routing_key=key)

    channel.queue_declare(queue=api_queue, durable=True, arguments=dlq_args)
    for key in USER_SYNC_ROUTING_KEYS:
        channel.queue_bind(queue=api_queue, exchange=exchange, routing_key=key)


def publish_to_rabbitmq(routing_key: str, payload: dict) -> None:
    connection = create_rabbitmq_connection()
    try:
        channel = connection.channel()
        declare_topology(channel)
        channel.confirm_delivery()

        body = json.dumps(payload, default=str).encode("utf-8")
        properties = pika.BasicProperties(
            delivery_mode=2,  # persistent message
            content_type="application/json",
            message_id=str(payload.get("event_id", "")),
            type=routing_key,
        )
        channel.basic_publish(
            exchange=settings.RABBITMQ_EXCHANGE,
            routing_key=routing_key,
            body=body,
            properties=properties,
            mandatory=False,
        )
    finally:
        if connection.is_open:
            connection.close()

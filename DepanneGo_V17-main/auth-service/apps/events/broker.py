import json

import pika
from django.conf import settings

AUTH_SUBSCRIBED_KEYS = ("user.status_changed",)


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
    auth_queue = settings.RABBITMQ_AUTH_QUEUE

    channel.exchange_declare(exchange=exchange, exchange_type="topic", durable=True)
    channel.exchange_declare(exchange=dlx_exchange, exchange_type="direct", durable=True)
    channel.queue_declare(queue=dlq_queue, durable=True)
    channel.queue_bind(queue=dlq_queue, exchange=dlx_exchange, routing_key=dlq_queue)

    channel.queue_declare(
        queue=auth_queue,
        durable=True,
        arguments={
            "x-dead-letter-exchange": dlx_exchange,
            "x-dead-letter-routing-key": dlq_queue,
        },
    )
    for key in AUTH_SUBSCRIBED_KEYS:
        channel.queue_bind(queue=auth_queue, exchange=exchange, routing_key=key)


def publish_to_rabbitmq(routing_key: str, payload: dict) -> None:
    connection = create_rabbitmq_connection()
    try:
        channel = connection.channel()
        declare_topology(channel)
        channel.confirm_delivery()

        body = json.dumps(payload, default=str).encode("utf-8")
        properties = pika.BasicProperties(
            delivery_mode=2,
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

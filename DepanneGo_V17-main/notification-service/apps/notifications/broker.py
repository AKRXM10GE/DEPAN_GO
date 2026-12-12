import pika
from django.conf import settings

NOTIFICATION_ROUTING_KEYS = (
    "request.created",
    "request.status_changed",
    "message.sent",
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

    channel.exchange_declare(exchange=exchange, exchange_type="topic", durable=True)
    channel.exchange_declare(exchange=dlx_exchange, exchange_type="direct", durable=True)
    channel.queue_declare(queue=dlq_queue, durable=True)
    channel.queue_bind(queue=dlq_queue, exchange=dlx_exchange, routing_key=dlq_queue)

    channel.queue_declare(
        queue=notif_queue,
        durable=True,
        arguments={
            "x-dead-letter-exchange": dlx_exchange,
            "x-dead-letter-routing-key": dlq_queue,
        },
    )
    for key in NOTIFICATION_ROUTING_KEYS:
        channel.queue_bind(queue=notif_queue, exchange=exchange, routing_key=key)

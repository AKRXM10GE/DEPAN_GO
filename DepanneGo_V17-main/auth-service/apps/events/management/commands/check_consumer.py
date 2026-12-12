import sys
from django.core.management.base import BaseCommand

from apps.events.consumer import get_consumer_health_snapshot


class Command(BaseCommand):
    help = "Verify auth-service RabbitMQ consumer heartbeat freshness."

    def handle(self, *args, **options):
        snap = get_consumer_health_snapshot()
        if not snap.get("connected"):
            self.stderr.write(f"Unhealthy consumer: {snap}")
            sys.exit(1)
        self.stdout.write(f"Consumer healthy: {snap['status']} ({snap['queue']})")

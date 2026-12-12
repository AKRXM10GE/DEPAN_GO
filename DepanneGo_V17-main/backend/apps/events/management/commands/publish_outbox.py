import time

from django.core.management.base import BaseCommand

from apps.events.publisher import relay_pending_outbox_events


class Command(BaseCommand):
    help = "Publish pending transactional outbox events to RabbitMQ."

    def add_arguments(self, parser):
        parser.add_argument(
            "--once",
            action="store_true",
            help="Run one relay batch and exit.",
        )
        parser.add_argument(
            "--interval",
            type=float,
            default=2.0,
            help="Polling interval in seconds when running continuously.",
        )

    def handle(self, *args, **options):
        once = options["once"]
        interval = max(0.2, float(options["interval"]))
        while True:
            summary = relay_pending_outbox_events()
            if summary["processed"] > 0 or once:
                self.stdout.write(
                    f"Outbox relay: processed={summary['processed']} "
                    f"published={summary['published']} failed={summary['failed']}"
                )
            if once:
                break
            time.sleep(interval)

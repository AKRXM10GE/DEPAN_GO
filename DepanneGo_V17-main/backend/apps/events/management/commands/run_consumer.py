from django.core.management.base import BaseCommand

from apps.events.consumer import consume_notification_events


class Command(BaseCommand):
    help = "Run the RabbitMQ consumer for DepanneGo domain events."

    def add_arguments(self, parser):
        parser.add_argument(
            "--max-messages",
            type=int,
            default=None,
            help="Stop after consuming at most N available messages (useful for tests/smoke).",
        )

    def handle(self, *args, **options):
        max_messages = options["max_messages"]
        self.stdout.write("Starting RabbitMQ consumer...")
        try:
            count = consume_notification_events(max_messages=max_messages)
            self.stdout.write(self.style.SUCCESS(f"Consumer finished ({count} messages)."))
        except KeyboardInterrupt:
            self.stdout.write("Consumer stopped.")

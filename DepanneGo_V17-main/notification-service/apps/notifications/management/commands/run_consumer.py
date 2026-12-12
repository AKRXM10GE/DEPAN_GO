from django.core.management.base import BaseCommand

from apps.notifications.consumer import consume_notification_events


class Command(BaseCommand):
    help = "Run RabbitMQ consumer for notification-service."

    def add_arguments(self, parser):
        parser.add_argument(
            "--max-messages",
            type=int,
            default=None,
            help="Stop after consuming at most N available messages.",
        )

    def handle(self, *args, **options):
        max_messages = options["max_messages"]
        self.stdout.write("Starting notification-service RabbitMQ consumer...")
        try:
            count = consume_notification_events(max_messages=max_messages)
            self.stdout.write(
                self.style.SUCCESS(f"Notification consumer finished ({count} messages).")
            )
        except KeyboardInterrupt:
            self.stdout.write("Notification consumer stopped.")

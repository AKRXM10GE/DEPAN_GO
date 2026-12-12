from django.core.management.base import BaseCommand

from apps.events.consumer import consume_api_user_events, supervise_api_user_consumer


class Command(BaseCommand):
    help = "Run the supervised RabbitMQ consumer for api-service user replica synchronization."

    def add_arguments(self, parser):
        parser.add_argument(
            "--max-messages",
            type=int,
            default=None,
            help="Stop after consuming at most N available messages (useful for tests/smoke).",
        )

    def handle(self, *args, **options):
        max_messages = options["max_messages"]
        self.stdout.write("Starting api-service RabbitMQ consumer...")
        try:
            if max_messages is not None:
                count = consume_api_user_events(max_messages=max_messages)
                self.stdout.write(
                    self.style.SUCCESS(f"Consumer finished ({count} messages).")
                )
            else:
                supervise_api_user_consumer()
        except KeyboardInterrupt:
            self.stdout.write("Consumer stopped.")

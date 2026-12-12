from django.core.management.base import BaseCommand

from apps.events.consumer import consume_auth_events, supervise_auth_consumer


class Command(BaseCommand):
    help = "Run the supervised RabbitMQ consumer for auth-service (user.status_changed)."

    def add_arguments(self, parser):
        parser.add_argument("--max-messages", type=int, default=None)

    def handle(self, *args, **options):
        max_messages = options["max_messages"]
        self.stdout.write("Starting auth-service RabbitMQ consumer...")
        try:
            if max_messages is not None:
                count = consume_auth_events(max_messages=max_messages)
                self.stdout.write(
                    self.style.SUCCESS(f"Auth consumer finished ({count} messages).")
                )
            else:
                supervise_auth_consumer()
        except KeyboardInterrupt:
            self.stdout.write("Auth consumer stopped.")

import os

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.accounts.models import User
from apps.accounts.serializers import build_user_event_payload
from apps.events.publisher import publish_domain_event


class Command(BaseCommand):
    help = "Create the initial platform administrator idempotently and publish user.registered."

    def add_arguments(self, parser):
        parser.add_argument("--email", default=os.getenv("DJANGO_ADMIN_EMAIL", ""))
        parser.add_argument("--password", default=os.getenv("DJANGO_ADMIN_PASSWORD", ""))
        parser.add_argument(
            "--full-name",
            default=os.getenv("DJANGO_ADMIN_FULL_NAME", "Platform Admin"),
        )
        parser.add_argument("--phone", default=os.getenv("DJANGO_ADMIN_PHONE", ""))

    def handle(self, *args, **options):
        email = User.objects.normalize_email(options["email"]).strip().lower()
        password = options["password"]
        full_name = (options["full_name"] or "Platform Admin").strip()
        phone = (options["phone"] or "").strip()

        if not email or not password:
            raise CommandError(
                "Provide --email and --password (or DJANGO_ADMIN_EMAIL / DJANGO_ADMIN_PASSWORD)."
            )

        existing = User.objects.filter(email__iexact=email).first()
        if existing is not None:
            self.stdout.write(f"Admin user '{email}' already exists (id={existing.id}).")
            return

        with transaction.atomic():
            admin = User.objects.create_superuser(
                email=email,
                password=password,
                full_name=full_name,
                phone=phone,
                event_version=1,
            )
            publish_domain_event(
                routing_key="user.registered",
                payload=build_user_event_payload(admin),
            )

        self.stdout.write(self.style.SUCCESS(f"Created initial admin '{email}' (id={admin.id})."))

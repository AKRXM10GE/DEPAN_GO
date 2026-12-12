"""Shared helpers for maintaining the local password-less User replica in api-service."""
import uuid

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from .models import User


def ensure_role_profile(user: User) -> None:
    """Idempotently ensure the role-specific profile exists for a local User replica."""
    if user.role == User.Role.DRIVER:
        from apps.drivers.models import DriverProfile

        DriverProfile.objects.get_or_create(user=user)
    elif user.role == User.Role.DEPANNEUR:
        from apps.depanneurs.models import DepanneurProfile

        DepanneurProfile.objects.get_or_create(user=user)
    elif user.role == User.Role.MECHANIC:
        from apps.mechanics.models import MechanicProfile

        MechanicProfile.objects.get_or_create(user=user)


def get_or_create_user_replica_from_claims(payload: dict) -> User:
    """Lazily create a local User replica from verified JWT claims without overwriting existing data."""
    user_uuid = uuid.UUID(str(payload["user_id"]))
    role = str(payload.get("role") or User.Role.DRIVER).upper()
    if role not in User.Role.values:
        role = User.Role.DRIVER

    email = (str(payload.get("email") or "")).strip().lower()
    if not email:
        email = f"{user_uuid}@replica.local"

    with transaction.atomic():
        user, created = User.objects.get_or_create(
            id=user_uuid,
            defaults={
                "email": email,
                "full_name": str(payload.get("full_name") or email.split("@")[0]),
                "phone": str(payload.get("phone") or ""),
                "role": role,
                "is_active": True,
                "is_staff": role == User.Role.ADMIN,
                "is_superuser": False,
            },
        )
        if created:
            user.set_unusable_password()
            user.save(update_fields=["password"])
            ensure_role_profile(user)
    return user


def _parse_event_datetime(payload: dict):
    raw = payload.get("updated_at") or payload.get("occurred_at")
    if not raw:
        return timezone.now()
    parsed = parse_datetime(str(raw))
    if parsed is None:
        return timezone.now()
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
    return parsed


def sync_user_replica_from_event(payload: dict) -> bool:
    """Idempotently upsert the local User replica from auth-service user events."""
    user_uuid = uuid.UUID(str(payload["user_id"]))
    role = str(payload.get("role") or User.Role.DRIVER).upper()
    if role not in User.Role.values:
        role = User.Role.DRIVER

    email = (str(payload.get("email") or "")).strip().lower() or f"{user_uuid}@replica.local"
    full_name = str(payload.get("full_name") or email.split("@")[0])
    phone = str(payload.get("phone") or "")
    is_active = bool(payload.get("is_active", True))
    avatar = payload.get("avatar") or None
    event_version = int(payload.get("event_version") or 0)
    event_dt = _parse_event_datetime(payload)

    with transaction.atomic():
        existing = User.objects.select_for_update().filter(id=user_uuid).first()
        if existing is None:
            user = User(
                id=user_uuid,
                email=email,
                full_name=full_name,
                phone=phone,
                role=role,
                avatar=avatar,
                is_active=is_active,
                is_staff=role == User.Role.ADMIN,
                is_superuser=False,
                auth_event_version=event_version,
                last_auth_event_at=event_dt,
            )
            user.set_unusable_password()
            user.save()
            ensure_role_profile(user)
            return True

        # Reject out-of-order / stale events so newer local state is never overwritten.
        if event_version and existing.auth_event_version and event_version < existing.auth_event_version:
            return False
        if existing.last_auth_event_at is not None and event_dt < existing.last_auth_event_at:
            return False

        existing.email = email
        existing.full_name = full_name
        existing.phone = phone
        existing.role = role
        if "avatar" in payload:
            existing.avatar = avatar
        existing.is_active = is_active
        existing.is_staff = existing.is_staff or (role == User.Role.ADMIN)
        if event_version > existing.auth_event_version:
            existing.auth_event_version = event_version
        existing.last_auth_event_at = event_dt
        existing.save(
            update_fields=[
                "email",
                "full_name",
                "phone",
                "role",
                "avatar",
                "is_active",
                "is_staff",
                "auth_event_version",
                "last_auth_event_at",
                "updated_at",
            ]
        )
        ensure_role_profile(existing)
        return True

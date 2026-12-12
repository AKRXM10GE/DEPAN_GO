import math
import secrets
from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.accounts.models import User
from apps.common.choices import ApprovalStatus
from apps.depanneurs.models import DepanneurProfile
from apps.events.publisher import publish_domain_event
from apps.mechanics.models import MechanicProfile
from apps.messaging.services import ensure_conversation_for_request
from apps.tracking.services import record_tracking_event

from .choices import (
    ALLOWED_TRANSITIONS_BY_MODE,
    ProviderType,
    RequestMode,
    RequestStatus,
    TERMINAL_STATUSES,
)
from .models import ServiceRequest

_REF_ALPHABET = "0123456789ABCDEFGHJKLMNPQRSTUVWXYZ"


def generate_reference_code():
    for _ in range(20):
        suffix = "".join(secrets.choice(_REF_ALPHABET) for _ in range(4))
        code = f"DG-{suffix}"
        if not ServiceRequest.objects.filter(reference_code=code).exists():
            return code
    suffix = "".join(secrets.choice(_REF_ALPHABET) for _ in range(8))
    return f"DG-{suffix}"


def _haversine_km(lat1, lon1, lat2, lon2):
    radius_km = 6371.0
    phi1 = math.radians(float(lat1))
    phi2 = math.radians(float(lat2))
    d_phi = math.radians(float(lat2) - float(lat1))
    d_lambda = math.radians(float(lon2) - float(lon1))

    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return Decimal(str(round(radius_km * c, 2)))


def calculate_initial_price_dzd(provider_type, provider, pickup_latitude, pickup_longitude):
    base_price = (provider.base_price or Decimal("0.00")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    if provider_type == ProviderType.DEPANNEUR:
        price_per_km = provider.price_per_km or Decimal("0.00")
        if provider.latitude is not None and provider.longitude is not None:
            distance_km = _haversine_km(
                provider.latitude,
                provider.longitude,
                pickup_latitude,
                pickup_longitude,
            )
            total = base_price + (price_per_km * distance_km)
            return total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return base_price


def _validate_provider_eligibility(provider_type, provider):
    expected_role = (
        User.Role.DEPANNEUR
        if provider_type == ProviderType.DEPANNEUR
        else User.Role.MECHANIC
    )
    if provider.user.role != expected_role:
        raise ValidationError({"provider_id": "Provider does not have the expected role."})

    if provider.approval_status != ApprovalStatus.APPROVED:
        raise ValidationError({"provider_id": "Selected provider is not approved."})

    if not provider.user.is_active:
        raise ValidationError({"provider_id": "Selected provider account is inactive."})

    if not provider.is_available:
        raise ValidationError({"provider_id": "Selected provider is currently unavailable."})

    if not provider.is_online:
        raise ValidationError({"provider_id": "Selected provider is currently offline."})

    if not provider.allows_direct_request:
        raise ValidationError(
            {"provider_id": "Selected provider does not allow direct requests."}
        )


def create_service_request(
    *,
    driver,
    provider_type,
    provider_id,
    problem_type,
    vehicle_label,
    issue_description,
    pickup_latitude,
    pickup_longitude,
    pickup_address="",
):
    if driver.role != User.Role.DRIVER:
        raise PermissionDenied("Only DRIVER users can create service requests.")

    with transaction.atomic():
        if provider_type == ProviderType.DEPANNEUR:
            provider = (
                DepanneurProfile.objects.select_related("user")
                .filter(id=provider_id)
                .first()
            )
            request_mode = RequestMode.LIVE_DISPATCH
            depanneur = provider
            mechanic = None
        elif provider_type == ProviderType.MECHANIC:
            provider = (
                MechanicProfile.objects.select_related("user")
                .filter(id=provider_id)
                .first()
            )
            request_mode = RequestMode.MECHANIC_REQUEST
            depanneur = None
            mechanic = provider
        else:
            raise ValidationError({"provider_type": "Invalid provider type."})

        if provider is None:
            raise ValidationError({"provider_id": "Selected provider does not exist."})

        _validate_provider_eligibility(provider_type, provider)

        price_dzd = calculate_initial_price_dzd(
            provider_type, provider, pickup_latitude, pickup_longitude
        )

        service_request = ServiceRequest.objects.create(
            reference_code=generate_reference_code(),
            driver=driver,
            provider_type=provider_type,
            depanneur=depanneur,
            mechanic=mechanic,
            request_mode=request_mode,
            problem_type=problem_type,
            vehicle_label=vehicle_label.strip(),
            issue_description=issue_description.strip(),
            pickup_latitude=pickup_latitude,
            pickup_longitude=pickup_longitude,
            pickup_address=pickup_address.strip(),
            price_dzd=price_dzd,
            status=RequestStatus.PENDING,
        )

        record_tracking_event(
            service_request=service_request,
            step_label=RequestStatus.PENDING,
            note="Service request created.",
        )

        ensure_conversation_for_request(service_request)
        provider_user = service_request.assigned_provider_user
        publish_domain_event(
            routing_key="request.created",
            payload={
                "request_id": str(service_request.id),
                "reference_code": service_request.reference_code,
                "request_mode": service_request.request_mode,
                "driver_id": str(service_request.driver_id),
                "provider_user_id": str(provider_user.id) if provider_user else None,
                "new_status": service_request.status,
            },
        )

    return service_request


def transition_request_status(*, service_request_id, actor_user, new_status, note=""):
    with transaction.atomic():
        service_request = (
            ServiceRequest.objects.select_for_update(of=("self",))
            .select_related("driver", "depanneur__user", "mechanic__user")
            .filter(id=service_request_id)
            .first()
        )
        if service_request is None:
            raise ValidationError("Service request not found.")

        if new_status == RequestStatus.CANCELLED:
            if service_request.driver_id != actor_user.id:
                raise PermissionDenied("Only the owning driver can cancel this request.")
        else:
            provider_user = service_request.assigned_provider_user
            if provider_user is None or provider_user.id != actor_user.id:
                raise PermissionDenied(
                    "Only the assigned provider can update this request status."
                )

        if service_request.status in TERMINAL_STATUSES:
            raise ValidationError(
                f"Cannot modify a request in terminal status {service_request.status}."
            )

        mode_transitions = ALLOWED_TRANSITIONS_BY_MODE.get(
            service_request.request_mode, {}
        )
        allowed_next = mode_transitions.get(service_request.status, frozenset())
        if new_status not in allowed_next:
            raise ValidationError(
                {
                    "status": (
                        f"Invalid status transition from {service_request.status} "
                        f"to {new_status} for {service_request.request_mode}."
                    )
                }
            )

        now = timezone.now()
        old_status = service_request.status
        service_request.status = new_status
        update_fields = ["status", "updated_at"]

        if new_status == RequestStatus.ACCEPTED:
            service_request.accepted_at = now
            update_fields.append("accepted_at")
        elif new_status == RequestStatus.COMPLETED:
            service_request.completed_at = now
            update_fields.append("completed_at")
        elif new_status == RequestStatus.CANCELLED:
            service_request.cancelled_at = now
            update_fields.append("cancelled_at")

        service_request.save(update_fields=update_fields)

        record_tracking_event(
            service_request=service_request,
            step_label=new_status,
            note=note or f"Status updated to {new_status}.",
        )

        provider_user = service_request.assigned_provider_user
        publish_domain_event(
            routing_key="request.status_changed",
            payload={
                "request_id": str(service_request.id),
                "reference_code": service_request.reference_code,
                "request_mode": service_request.request_mode,
                "driver_id": str(service_request.driver_id),
                "provider_user_id": str(provider_user.id) if provider_user else None,
                "old_status": old_status,
                "new_status": new_status,
            },
        )

    return service_request


def update_diagnostic_note(*, service_request_id, actor_user, diagnostic_note):
    with transaction.atomic():
        service_request = (
            ServiceRequest.objects.select_for_update(of=("self",))
            .select_related("mechanic__user")
            .filter(id=service_request_id)
            .first()
        )
        if service_request is None:
            raise ValidationError("Service request not found.")

        if (
            service_request.mechanic_id is None
            or service_request.mechanic.user_id != actor_user.id
        ):
            raise PermissionDenied(
                "Only the assigned mechanic can update the diagnostic note."
            )

        if service_request.status in TERMINAL_STATUSES:
            raise ValidationError(
                f"Cannot update diagnostic note for a {service_request.status} request."
            )

        service_request.diagnostic_note = diagnostic_note.strip()
        service_request.save(update_fields=["diagnostic_note", "updated_at"])

    return service_request

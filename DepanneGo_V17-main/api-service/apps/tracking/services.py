from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.service_requests.choices import (
    ACTIVE_TRACKING_STATUSES,
    RequestStatus,
    WORKFLOW_STEP_ORDER,
)

from .models import GpsLocation, TrackingEvent


def record_tracking_event(service_request, step_label, note=""):
    last_event = (
        TrackingEvent.objects.filter(service_request=service_request)
        .order_by("-step_index")
        .first()
    )

    if last_event is None:
        if step_label != RequestStatus.PENDING:
            raise ValidationError("Initial tracking event must be PENDING.")
        next_index = 0
    else:
        workflow = WORKFLOW_STEP_ORDER.get(service_request.request_mode, [])
        if (
            step_label in workflow
            and last_event.step_label in workflow
            and workflow.index(step_label) <= workflow.index(last_event.step_label)
        ):
            raise ValidationError(
                f"Tracking event order invalid: {last_event.step_label} -> {step_label}."
            )
        next_index = last_event.step_index + 1

    return TrackingEvent.objects.create(
        service_request=service_request,
        step_index=next_index,
        step_label=step_label,
        note=note or "",
    )


def record_provider_location(service_request, actor_user, latitude, longitude):
    if service_request.assigned_provider_user != actor_user:
        raise PermissionDenied(
            "Only the assigned provider can submit GPS updates for this request."
        )

    if service_request.status not in ACTIVE_TRACKING_STATUSES:
        raise ValidationError(
            "GPS updates are only allowed for active in-progress requests."
        )

    lat = Decimal(str(latitude))
    lon = Decimal(str(longitude))
    if not (Decimal("-90") <= lat <= Decimal("90")):
        raise ValidationError({"latitude": "Latitude must be between -90 and 90."})
    if not (Decimal("-180") <= lon <= Decimal("180")):
        raise ValidationError({"longitude": "Longitude must be between -180 and 180."})

    with transaction.atomic():
        latest = (
            GpsLocation.objects.filter(service_request=service_request)
            .order_by("-recorded_at")
            .first()
        )
        if (
            latest is not None
            and latest.latitude == lat
            and latest.longitude == lon
            and (timezone.now() - latest.recorded_at) < timedelta(seconds=5)
        ):
            return latest

        return GpsLocation.objects.create(
            user=actor_user,
            service_request=service_request,
            latitude=lat,
            longitude=lon,
        )


def get_tracking_summary(service_request):
    events = list(
        TrackingEvent.objects.filter(service_request=service_request).order_by(
            "step_index", "created_at"
        )
    )
    latest_location = (
        GpsLocation.objects.filter(service_request=service_request)
        .order_by("-recorded_at")
        .first()
    )
    current_step = events[-1].step_index if events else 0

    return {
        "request_id": service_request.id,
        "reference_code": service_request.reference_code,
        "current_status": service_request.status,
        "current_step": current_step,
        "timeline": events,
        "latest_provider_location": (
            {
                "latitude": str(latest_location.latitude),
                "longitude": str(latest_location.longitude),
            }
            if latest_location is not None
            else None
        ),
        "latest_location_timestamp": (
            latest_location.recorded_at if latest_location is not None else None
        ),
        "diagnostic_note": service_request.diagnostic_note,
    }

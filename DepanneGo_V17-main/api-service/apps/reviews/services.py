from decimal import Decimal, ROUND_HALF_UP

from django.db import IntegrityError, transaction
from django.db.models import Avg, Count
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.accounts.models import User
from apps.depanneurs.models import DepanneurProfile
from apps.mechanics.models import MechanicProfile
from apps.service_requests.choices import ProviderType, RequestStatus
from apps.service_requests.models import ServiceRequest

from .choices import MAX_COMMENT_LENGTH, MAX_RATING, MIN_RATING
from .models import Review


def recalculate_provider_rating(*, provider_type, provider_id):
    if provider_type == ProviderType.DEPANNEUR:
        stats = Review.objects.filter(depanneur_id=provider_id).aggregate(
            avg=Avg("rating"),
            count=Count("id"),
        )
        avg = (
            Decimal(str(stats["avg"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if stats["avg"] is not None
            else Decimal("0.00")
        )
        DepanneurProfile.objects.filter(id=provider_id).update(
            rating_average=avg,
            total_reviews=stats["count"] or 0,
        )
    elif provider_type == ProviderType.MECHANIC:
        stats = Review.objects.filter(mechanic_id=provider_id).aggregate(
            avg=Avg("rating"),
            count=Count("id"),
        )
        avg = (
            Decimal(str(stats["avg"])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if stats["avg"] is not None
            else Decimal("0.00")
        )
        MechanicProfile.objects.filter(id=provider_id).update(
            rating_average=avg,
            total_reviews=stats["count"] or 0,
        )


def create_review(*, service_request_id, driver, rating, comment=""):
    if driver.role != User.Role.DRIVER:
        raise PermissionDenied("Only DRIVER users can submit reviews.")

    if not (MIN_RATING <= rating <= MAX_RATING):
        raise ValidationError(
            {"rating": f"Rating must be between {MIN_RATING} and {MAX_RATING}."}
        )

    cleaned_comment = (comment or "").strip()
    if len(cleaned_comment) > MAX_COMMENT_LENGTH:
        raise ValidationError(
            {"comment": f"Comment cannot exceed {MAX_COMMENT_LENGTH} characters."}
        )

    with transaction.atomic():
        service_request = (
            ServiceRequest.objects.select_for_update(of=("self",))
            .filter(id=service_request_id)
            .first()
        )
        if service_request is None:
            raise ValidationError({"service_request_id": "Service request not found."})

        if service_request.driver_id != driver.id:
            raise PermissionDenied(
                "You can only review your own service requests."
            )

        if service_request.status != RequestStatus.COMPLETED:
            raise ValidationError(
                {"service_request_id": "Only COMPLETED service requests can be reviewed."}
            )

        if Review.objects.filter(service_request=service_request).exists():
            raise ValidationError(
                {"service_request_id": "This service request has already been reviewed."}
            )

        try:
            review = Review.objects.create(
                service_request=service_request,
                driver=driver,
                provider_type=service_request.provider_type,
                depanneur=service_request.depanneur,
                mechanic=service_request.mechanic,
                rating=rating,
                comment=cleaned_comment,
            )
        except IntegrityError:
            raise ValidationError(
                {"service_request_id": "This service request has already been reviewed."}
            )

        provider_id = (
            service_request.depanneur_id
            if service_request.provider_type == ProviderType.DEPANNEUR
            else service_request.mechanic_id
        )
        recalculate_provider_rating(
            provider_type=service_request.provider_type,
            provider_id=provider_id,
        )

    return review

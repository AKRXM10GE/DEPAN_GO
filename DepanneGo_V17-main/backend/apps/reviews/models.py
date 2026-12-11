import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from apps.service_requests.choices import ProviderType, RequestStatus

from .choices import MAX_COMMENT_LENGTH, MAX_RATING, MIN_RATING


class Review(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    service_request = models.OneToOneField(
        "service_requests.ServiceRequest",
        on_delete=models.CASCADE,
        related_name="review",
    )
    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews",
    )
    provider_type = models.CharField(
        max_length=20,
        choices=ProviderType.choices,
    )
    depanneur = models.ForeignKey(
        "depanneurs.DepanneurProfile",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="reviews",
    )
    mechanic = models.ForeignKey(
        "mechanics.MechanicProfile",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="reviews",
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(MIN_RATING), MaxValueValidator(MAX_RATING)]
    )
    comment = models.TextField(
        max_length=MAX_COMMENT_LENGTH,
        blank=True,
        default="",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "reviews_review"
        ordering = ["-created_at"]
        verbose_name = "review"
        verbose_name_plural = "reviews"
        indexes = [
            models.Index(fields=["depanneur", "-created_at"]),
            models.Index(fields=["mechanic", "-created_at"]),
            models.Index(fields=["driver", "-created_at"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(rating__gte=MIN_RATING, rating__lte=MAX_RATING),
                name="review_rating_between_1_and_5",
            ),
            models.CheckConstraint(
                condition=(
                    Q(
                        provider_type="DEPANNEUR",
                        depanneur__isnull=False,
                        mechanic__isnull=True,
                    )
                    | Q(
                        provider_type="MECHANIC",
                        mechanic__isnull=False,
                        depanneur__isnull=True,
                    )
                ),
                name="review_valid_provider_relation",
            ),
        ]

    def clean(self):
        super().clean()
        if self.rating is not None and not (MIN_RATING <= self.rating <= MAX_RATING):
            raise ValidationError(
                {"rating": f"Rating must be between {MIN_RATING} and {MAX_RATING}."}
            )

        if self.service_request_id:
            sr = self.service_request
            if sr.status != RequestStatus.COMPLETED:
                raise ValidationError(
                    {"service_request": "Only COMPLETED requests can be reviewed."}
                )
            if self.driver_id != sr.driver_id:
                raise ValidationError(
                    {"driver": "Reviewer must be the driver of the ServiceRequest."}
                )
            if self.provider_type != sr.provider_type:
                raise ValidationError(
                    {"provider_type": "Provider type must match the ServiceRequest."}
                )
            if self.depanneur_id != sr.depanneur_id or self.mechanic_id != sr.mechanic_id:
                raise ValidationError(
                    "Reviewed provider must match the provider assigned to the ServiceRequest."
                )

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"Review({self.service_request.reference_code}: {self.rating}/5)"

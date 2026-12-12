import uuid
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from .choices import ProblemType, ProviderType, RequestMode, RequestStatus


class ServiceRequest(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference_code = models.CharField(
        max_length=20,
        unique=True,
        editable=False,
    )
    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="service_requests",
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
        related_name="service_requests",
    )
    mechanic = models.ForeignKey(
        "mechanics.MechanicProfile",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="service_requests",
    )
    request_mode = models.CharField(
        max_length=30,
        choices=RequestMode.choices,
    )
    problem_type = models.CharField(
        max_length=20,
        choices=ProblemType.choices,
        default=ProblemType.OTHER,
    )
    vehicle_label = models.CharField(max_length=255, blank=True, default="")
    issue_description = models.TextField(blank=True, default="")
    pickup_latitude = models.DecimalField(max_digits=9, decimal_places=6)
    pickup_longitude = models.DecimalField(max_digits=9, decimal_places=6)
    pickup_address = models.CharField(max_length=255, blank=True, default="")
    price_dzd = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    status = models.CharField(
        max_length=30,
        choices=RequestStatus.choices,
        default=RequestStatus.PENDING,
    )
    diagnostic_note = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "service_requests_service_request"
        ordering = ["-created_at"]
        verbose_name = "service request"
        verbose_name_plural = "service requests"
        indexes = [
            models.Index(fields=["driver", "status"]),
            models.Index(fields=["depanneur", "status"]),
            models.Index(fields=["mechanic", "status"]),
            models.Index(fields=["reference_code"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(
                        provider_type="DEPANNEUR",
                        request_mode="LIVE_DISPATCH",
                        depanneur__isnull=False,
                        mechanic__isnull=True,
                    )
                    | Q(
                        provider_type="MECHANIC",
                        request_mode="MECHANIC_REQUEST",
                        mechanic__isnull=False,
                        depanneur__isnull=True,
                    )
                ),
                name="service_request_valid_provider_relation",
            ),
        ]

    @property
    def assigned_provider(self):
        return self.depanneur if self.depanneur_id else self.mechanic

    @property
    def assigned_provider_user(self):
        provider = self.assigned_provider
        return provider.user if provider is not None else None

    def clean(self):
        super().clean()
        if self.driver_id and self.driver.role != self.driver.Role.DRIVER:
            raise ValidationError(
                {"driver": "Only DRIVER users can own a service request."}
            )

        if self.depanneur_id and self.mechanic_id:
            raise ValidationError(
                "A service request cannot belong to both a depanneur and a mechanic."
            )

        if self.provider_type == ProviderType.DEPANNEUR:
            if not self.depanneur_id or self.mechanic_id:
                raise ValidationError(
                    "DEPANNEUR requests require depanneur and must not set mechanic."
                )
            if self.request_mode != RequestMode.LIVE_DISPATCH:
                raise ValidationError(
                    {"request_mode": "DEPANNEUR requests must use LIVE_DISPATCH mode."}
                )
        elif self.provider_type == ProviderType.MECHANIC:
            if not self.mechanic_id or self.depanneur_id:
                raise ValidationError(
                    "MECHANIC requests require mechanic and must not set depanneur."
                )
            if self.request_mode != RequestMode.MECHANIC_REQUEST:
                raise ValidationError(
                    {"request_mode": "MECHANIC requests must use MECHANIC_REQUEST mode."}
                )
        else:
            raise ValidationError({"provider_type": "Invalid provider type."})

        if self.pickup_latitude is not None and not (
            Decimal("-90") <= self.pickup_latitude <= Decimal("90")
        ):
            raise ValidationError(
                {"pickup_latitude": "Latitude must be between -90 and 90."}
            )
        if self.pickup_longitude is not None and not (
            Decimal("-180") <= self.pickup_longitude <= Decimal("180")
        ):
            raise ValidationError(
                {"pickup_longitude": "Longitude must be between -180 and 180."}
            )

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.reference_code} ({self.status})"

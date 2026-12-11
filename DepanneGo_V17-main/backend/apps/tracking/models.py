import uuid
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class TrackingEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    service_request = models.ForeignKey(
        "service_requests.ServiceRequest",
        on_delete=models.CASCADE,
        related_name="tracking_events",
    )
    step_index = models.PositiveIntegerField()
    step_label = models.CharField(max_length=50)
    note = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "tracking_tracking_event"
        ordering = ["step_index", "created_at"]
        verbose_name = "tracking event"
        verbose_name_plural = "tracking events"
        constraints = [
            models.UniqueConstraint(
                fields=["service_request", "step_index"],
                name="unique_tracking_step_per_request",
            ),
        ]

    def __str__(self):
        return f"{self.service_request.reference_code} [{self.step_index}] {self.step_label}"


class GpsLocation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="gps_locations",
    )
    service_request = models.ForeignKey(
        "service_requests.ServiceRequest",
        on_delete=models.CASCADE,
        related_name="gps_locations",
    )
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "tracking_gps_location"
        ordering = ["-recorded_at"]
        verbose_name = "GPS location"
        verbose_name_plural = "GPS locations"
        indexes = [
            models.Index(fields=["service_request", "-recorded_at"]),
        ]

    def clean(self):
        super().clean()
        if self.latitude is not None and not (
            Decimal("-90") <= self.latitude <= Decimal("90")
        ):
            raise ValidationError(
                {"latitude": "Latitude must be between -90 and 90."}
            )
        if self.longitude is not None and not (
            Decimal("-180") <= self.longitude <= Decimal("180")
        ):
            raise ValidationError(
                {"longitude": "Longitude must be between -180 and 180."}
            )

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"GPS({self.service_request.reference_code}: {self.latitude}, {self.longitude})"

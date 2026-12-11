import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class DriverProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="driver_profile",
    )
    vehicle_type = models.CharField(max_length=100, blank=True, default="")
    vehicle_brand = models.CharField(max_length=100, blank=True, default="")
    vehicle_model = models.CharField(max_length=100, blank=True, default="")
    vehicle_year = models.PositiveIntegerField(null=True, blank=True)
    vehicle_registration = models.CharField(max_length=50, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "drivers_driver_profile"
        ordering = ["-created_at"]
        verbose_name = "driver profile"
        verbose_name_plural = "driver profiles"

    def clean(self):
        super().clean()
        if self.user_id and self.user.role != self.user.Role.DRIVER:
            raise ValidationError(
                {"user": "Only users with the DRIVER role can own a DriverProfile."}
            )

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"DriverProfile({self.user.email})"

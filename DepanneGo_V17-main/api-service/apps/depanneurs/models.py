import uuid
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.common.choices import ApprovalStatus


class DepanneurProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="depanneur_profile",
    )
    business_name = models.CharField(max_length=255, blank=True, default="")
    phone = models.CharField(max_length=30, blank=True, default="")
    description = models.TextField(blank=True, default="")
    truck_type = models.CharField(max_length=100, blank=True, default="")
    vehicle_description = models.TextField(blank=True, default="")
    license_number = models.CharField(max_length=100, blank=True, default="")
    commune = models.CharField(max_length=100, blank=True, default="")
    city = models.CharField(max_length=100, blank=True, default="")
    address = models.CharField(max_length=255, blank=True, default="")
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    price_per_km = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    base_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    is_available = models.BooleanField(default=True)
    is_online = models.BooleanField(default=False)
    approval_status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
    )
    rating_average = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    total_reviews = models.PositiveIntegerField(default=0)
    allows_direct_request = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "depanneurs_depanneur_profile"
        ordering = ["-created_at"]
        verbose_name = "depanneur profile"
        verbose_name_plural = "depanneur profiles"

    def clean(self):
        super().clean()
        if self.user_id and self.user.role != self.user.Role.DEPANNEUR:
            raise ValidationError(
                {"user": "Only users with the DEPANNEUR role can own a DepanneurProfile."}
            )

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        label = self.business_name or self.user.email
        return f"DepanneurProfile({label} - {self.approval_status})"

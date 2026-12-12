import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class ServiceItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True, default="")
    category = models.CharField(max_length=100, blank=True, default="")
    icon = models.CharField(max_length=100, blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "service_catalog_service_item"
        ordering = ["name"]
        verbose_name = "service item"
        verbose_name_plural = "service items"

    def __str__(self):
        return self.name


class ProviderService(models.Model):
    class ProviderType(models.TextChoices):
        DEPANNEUR = "DEPANNEUR", "Depanneur"
        MECHANIC = "MECHANIC", "Mechanic"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    provider_type = models.CharField(
        max_length=20,
        choices=ProviderType.choices,
    )
    depanneur = models.ForeignKey(
        "depanneurs.DepanneurProfile",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="provider_services",
    )
    mechanic = models.ForeignKey(
        "mechanics.MechanicProfile",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="provider_services",
    )
    service = models.ForeignKey(
        ServiceItem,
        on_delete=models.CASCADE,
        related_name="provider_services",
    )
    custom_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "service_catalog_provider_service"
        ordering = ["-created_at"]
        verbose_name = "provider service"
        verbose_name_plural = "provider services"
        constraints = [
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
                name="provider_service_single_provider_type",
            ),
            models.UniqueConstraint(
                fields=["depanneur", "service"],
                condition=Q(depanneur__isnull=False),
                name="unique_depanneur_service",
            ),
            models.UniqueConstraint(
                fields=["mechanic", "service"],
                condition=Q(mechanic__isnull=False),
                name="unique_mechanic_service",
            ),
        ]

    def clean(self):
        super().clean()
        if self.depanneur_id and self.mechanic_id:
            raise ValidationError(
                "A ProviderService cannot belong to both a Depanneur and a Mechanic."
            )

        if self.provider_type == self.ProviderType.DEPANNEUR:
            if not self.depanneur_id or self.mechanic_id:
                raise ValidationError(
                    "DEPANNEUR provider_type requires depanneur and must not set mechanic."
                )
            if self.depanneur.user.role != self.depanneur.user.Role.DEPANNEUR:
                raise ValidationError(
                    {"depanneur": "Associated user must have the DEPANNEUR role."}
                )
        elif self.provider_type == self.ProviderType.MECHANIC:
            if not self.mechanic_id or self.depanneur_id:
                raise ValidationError(
                    "MECHANIC provider_type requires mechanic and must not set depanneur."
                )
            if self.mechanic.user.role != self.mechanic.user.Role.MECHANIC:
                raise ValidationError(
                    {"mechanic": "Associated user must have the MECHANIC role."}
                )
        else:
            raise ValidationError({"provider_type": "Invalid provider type."})

    def save(self, *args, **kwargs):
        self.clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        owner = self.depanneur or self.mechanic
        return f"{owner} -> {self.service.name}"

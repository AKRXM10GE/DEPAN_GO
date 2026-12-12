import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models

from .managers import UserManager


class User(AbstractUser):
    class Role(models.TextChoices):
        DRIVER = "DRIVER", "Driver"
        DEPANNEUR = "DEPANNEUR", "Depanneur"
        MECHANIC = "MECHANIC", "Mechanic"
        ADMIN = "ADMIN", "Admin"

    PUBLIC_REGISTRATION_ROLES = (
        Role.DRIVER,
        Role.DEPANNEUR,
        Role.MECHANIC,
    )

    username = None
    first_name = None
    last_name = None

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField("email address", unique=True)
    full_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=30, blank=True, default="")
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.DRIVER,
    )
    avatar = models.ImageField(upload_to="avatars/", null=True, blank=True)
    auth_event_version = models.PositiveBigIntegerField(default=0)
    last_auth_event_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    objects = UserManager()

    class Meta:
        db_table = "accounts_user"
        ordering = ["-date_joined"]
        verbose_name = "user"
        verbose_name_plural = "users"

    def __str__(self):
        return f"{self.email} ({self.role})"

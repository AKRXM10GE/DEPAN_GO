from django.db import models


class AdminAction(models.TextChoices):
    USER_ACTIVATED = "USER_ACTIVATED", "User Activated"
    USER_DEACTIVATED = "USER_DEACTIVATED", "User Deactivated"
    PROFESSIONAL_APPROVED = "PROFESSIONAL_APPROVED", "Professional Approved"
    PROFESSIONAL_REJECTED = "PROFESSIONAL_REJECTED", "Professional Rejected"
    PROFESSIONAL_SUSPENDED = "PROFESSIONAL_SUSPENDED", "Professional Suspended"
    REVIEW_DELETED = "REVIEW_DELETED", "Review Deleted"

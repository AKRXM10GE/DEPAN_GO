from django.db import models


class NotificationType(models.TextChoices):
    REQUEST_CREATED = "REQUEST_CREATED", "Request Created"
    REQUEST_ACCEPTED = "REQUEST_ACCEPTED", "Request Accepted"
    REQUEST_REFUSED = "REQUEST_REFUSED", "Request Refused"
    REQUEST_STATUS_UPDATED = "REQUEST_STATUS_UPDATED", "Request Status Updated"
    REQUEST_CANCELLED = "REQUEST_CANCELLED", "Request Cancelled"
    NEW_MESSAGE = "NEW_MESSAGE", "New Message"


class RequestStatus:
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    REFUSED = "REFUSED"
    CANCELLED = "CANCELLED"

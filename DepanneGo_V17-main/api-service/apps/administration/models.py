import uuid

from django.conf import settings
from django.db import models

from .choices import AdminAction


class AdminAuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="admin_audit_logs",
    )
    action = models.CharField(max_length=40, choices=AdminAction.choices)
    target_type = models.CharField(max_length=50)
    target_id = models.UUIDField()
    reason = models.TextField(blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "administration_audit_log"
        ordering = ["-created_at"]
        verbose_name = "admin audit log"
        verbose_name_plural = "admin audit logs"
        indexes = [
            models.Index(fields=["-created_at"]),
            models.Index(fields=["target_type", "target_id"]),
        ]

    def __str__(self):
        return f"{self.action} ({self.target_type}:{self.target_id})"

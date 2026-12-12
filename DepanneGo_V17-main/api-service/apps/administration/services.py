import json
import logging
import urllib.error
import urllib.request
from datetime import datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.db import transaction
from django.db.models import Avg, Count, Q
from django.db.models.functions import TruncDay, TruncMonth, TruncWeek, TruncYear
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework.exceptions import NotFound, ValidationError

from apps.accounts.models import User
from apps.common.choices import ApprovalStatus
from apps.events.consul_support import discover_service_url
from apps.events.publisher import publish_domain_event
from apps.depanneurs.models import DepanneurProfile
from apps.mechanics.models import MechanicProfile
from apps.messaging.models import Conversation, Message
from apps.reviews.models import Review
from apps.reviews.services import recalculate_provider_rating
from apps.service_requests.choices import (
    ACTIVE_TRACKING_STATUSES,
    ProviderType,
    RequestStatus,
)
from apps.service_requests.models import ServiceRequest

from .choices import AdminAction
from .models import AdminAuditLog

logger = logging.getLogger(__name__)

_TRUNC_FUNCS = {
    "day": TruncDay,
    "week": TruncWeek,
    "month": TruncMonth,
    "year": TruncYear,
}

_DEFAULT_SPAN_DAYS = {
    "day": 30,
    "week": 84,
    "month": 365,
    "year": 1825,
}

_MAX_SPAN_DAYS = 1830


def log_admin_action(*, admin, action, target_type, target_id, reason="", metadata=None):
    return AdminAuditLog.objects.create(
        admin=admin,
        action=action,
        target_type=target_type,
        target_id=target_id,
        reason=reason or "",
        metadata=metadata or {},
    )


def fetch_notification_stats():
    base_url = (discover_service_url("notification-service") or "").strip().rstrip("/")
    if not base_url:
        base_url = getattr(settings, "NOTIFICATION_SERVICE_URL", "").strip().rstrip("/")
    if not base_url:
        return {"total_notifications": 0, "unread_notifications": 0, "available": False}

    url = f"{base_url}/internal/notifications/stats/"
    secret = getattr(settings, "INTERNAL_SERVICE_SECRET", "")
    timeout = float(getattr(settings, "NOTIFICATION_STATS_TIMEOUT", 1.5))
    req = urllib.request.Request(
        url,
        headers={"X-Internal-Secret": secret, "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return {
                "total_notifications": int(data.get("total_notifications", 0)),
                "unread_notifications": int(data.get("unread_notifications", 0)),
            }
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
        logger.warning("notification-service stats unavailable: %s", exc)
        return {"total_notifications": 0, "unread_notifications": 0, "available": False}


def get_dashboard_stats():
    user_stats = User.objects.aggregate(
        total_users=Count("id"),
        total_drivers=Count("id", filter=Q(role=User.Role.DRIVER)),
        total_depanneurs=Count("id", filter=Q(role=User.Role.DEPANNEUR)),
        total_mechanics=Count("id", filter=Q(role=User.Role.MECHANIC)),
        active_users=Count("id", filter=Q(is_active=True)),
        inactive_users=Count("id", filter=Q(is_active=False)),
    )

    dep_stats = DepanneurProfile.objects.aggregate(
        pending_depanneurs=Count("id", filter=Q(approval_status=ApprovalStatus.PENDING)),
        approved_depanneurs=Count("id", filter=Q(approval_status=ApprovalStatus.APPROVED)),
        rejected_depanneurs=Count("id", filter=Q(approval_status=ApprovalStatus.REJECTED)),
        suspended_depanneurs=Count("id", filter=Q(approval_status=ApprovalStatus.SUSPENDED)),
    )

    mech_stats = MechanicProfile.objects.aggregate(
        pending_mechanics=Count("id", filter=Q(approval_status=ApprovalStatus.PENDING)),
        approved_mechanics=Count("id", filter=Q(approval_status=ApprovalStatus.APPROVED)),
        rejected_mechanics=Count("id", filter=Q(approval_status=ApprovalStatus.REJECTED)),
        suspended_mechanics=Count("id", filter=Q(approval_status=ApprovalStatus.SUSPENDED)),
    )

    req_stats = ServiceRequest.objects.aggregate(
        total_requests=Count("id"),
        pending_requests=Count("id", filter=Q(status=RequestStatus.PENDING)),
        accepted_requests=Count("id", filter=Q(status=RequestStatus.ACCEPTED)),
        active_requests=Count("id", filter=Q(status__in=ACTIVE_TRACKING_STATUSES)),
        completed_requests=Count("id", filter=Q(status=RequestStatus.COMPLETED)),
        refused_requests=Count("id", filter=Q(status=RequestStatus.REFUSED)),
        cancelled_requests=Count("id", filter=Q(status=RequestStatus.CANCELLED)),
    )

    rev_stats = Review.objects.aggregate(
        total_reviews=Count("id"),
        avg_rating=Avg("rating"),
    )
    avg_rating = (
        Decimal(str(rev_stats["avg_rating"])).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        if rev_stats["avg_rating"] is not None
        else Decimal("0.00")
    )

    notif_stats = fetch_notification_stats()

    return {
        "users": user_stats,
        "providers": {
            **dep_stats,
            **mech_stats,
        },
        "service_requests": req_stats,
        "reviews": {
            "total_reviews": rev_stats["total_reviews"] or 0,
            "average_platform_rating": str(avg_rating),
        },
        "messaging": {
            "total_conversations": Conversation.objects.count(),
            "total_messages": Message.objects.count(),
        },
        "notifications": notif_stats,
    }


def _parse_date_range(period, date_from_str, date_to_str):
    if period not in _TRUNC_FUNCS:
        raise ValidationError(
            {"period": "Invalid period. Allowed values: day, week, month, year."}
        )

    today = timezone.localdate()
    if date_to_str:
        date_to = parse_date(date_to_str)
        if date_to is None:
            raise ValidationError({"date_to": "Invalid date format. Use YYYY-MM-DD."})
    else:
        date_to = today

    if date_from_str:
        date_from = parse_date(date_from_str)
        if date_from is None:
            raise ValidationError({"date_from": "Invalid date format. Use YYYY-MM-DD."})
    else:
        date_from = date_to - timedelta(days=_DEFAULT_SPAN_DAYS[period])

    if date_from > date_to:
        raise ValidationError({"date_from": "date_from cannot be after date_to."})

    if (date_to - date_from).days > _MAX_SPAN_DAYS:
        raise ValidationError(
            {"date_from": f"Date range cannot exceed {_MAX_SPAN_DAYS} days."}
        )

    return date_from, date_to


def _aggregate_series(queryset, date_field, trunc_cls, start_dt, end_dt):
    rows = (
        queryset.filter(**{f"{date_field}__gte": start_dt, f"{date_field}__lte": end_dt})
        .annotate(bucket=trunc_cls(date_field))
        .values("bucket")
        .annotate(count=Count("id"))
        .order_by("bucket")
    )
    return [
        {
            "date": row["bucket"].date().isoformat()
            if hasattr(row["bucket"], "date")
            else str(row["bucket"]),
            "count": row["count"],
        }
        for row in rows
    ]


def get_dashboard_activity(*, period="day", date_from_str=None, date_to_str=None):
    date_from, date_to = _parse_date_range(period, date_from_str, date_to_str)
    tz = timezone.get_current_timezone()
    start_dt = timezone.make_aware(datetime.combine(date_from, time.min), tz)
    end_dt = timezone.make_aware(datetime.combine(date_to, time.max), tz)
    trunc_cls = _TRUNC_FUNCS[period]

    return {
        "period": period,
        "date_from": date_from.isoformat(),
        "date_to": date_to.isoformat(),
        "timezone": str(tz),
        "requests_created": _aggregate_series(
            ServiceRequest.objects.all(), "created_at", trunc_cls, start_dt, end_dt
        ),
        "requests_completed": _aggregate_series(
            ServiceRequest.objects.filter(
                status=RequestStatus.COMPLETED, completed_at__isnull=False
            ),
            "completed_at",
            trunc_cls,
            start_dt,
            end_dt,
        ),
        "new_users": _aggregate_series(
            User.objects.all(), "date_joined", trunc_cls, start_dt, end_dt
        ),
        "new_reviews": _aggregate_series(
            Review.objects.all(), "created_at", trunc_cls, start_dt, end_dt
        ),
        "revenue": {
            "available": False,
            "reason": "Payment integration is not implemented yet.",
        },
    }


def set_user_active_status(*, admin_user, target_user, is_active, reason=""):
    if target_user.id == admin_user.id and not is_active:
        raise ValidationError({"is_active": "Administrators cannot deactivate their own account."})

    with transaction.atomic():
        if target_user.is_active != is_active:
            status_ts = timezone.now()
            target_user.is_active = is_active
            target_user.last_auth_event_at = status_ts
            target_user.save(
                update_fields=["is_active", "last_auth_event_at", "updated_at"]
            )
            log_admin_action(
                admin=admin_user,
                action=(
                    AdminAction.USER_ACTIVATED
                    if is_active
                    else AdminAction.USER_DEACTIVATED
                ),
                target_type="User",
                target_id=target_user.id,
                reason=reason,
            )
            publish_domain_event(
                "user.status_changed",
                {
                    "user_id": str(target_user.id),
                    "is_active": is_active,
                    "reason": reason,
                    "updated_at": status_ts.isoformat(),
                },
            )
    return target_user


def get_professional_by_id(professional_id):
    depanneur = (
        DepanneurProfile.objects.select_related("user")
        .filter(id=professional_id)
        .first()
    )
    if depanneur is not None:
        return depanneur, ProviderType.DEPANNEUR

    mechanic = (
        MechanicProfile.objects.select_related("user")
        .filter(id=professional_id)
        .first()
    )
    if mechanic is not None:
        return mechanic, ProviderType.MECHANIC

    raise NotFound("Professional profile not found.")


def update_professional_approval(*, admin_user, professional_id, target_status, reason=""):
    action_map = {
        ApprovalStatus.APPROVED: AdminAction.PROFESSIONAL_APPROVED,
        ApprovalStatus.REJECTED: AdminAction.PROFESSIONAL_REJECTED,
        ApprovalStatus.SUSPENDED: AdminAction.PROFESSIONAL_SUSPENDED,
    }

    with transaction.atomic():
        profile, provider_type = get_professional_by_id(professional_id)
        if target_status == ApprovalStatus.APPROVED and not profile.user.is_active:
            raise ValidationError(
                {"user": "Cannot approve a professional whose user account is inactive."}
            )

        profile.approval_status = target_status
        profile.save(update_fields=["approval_status", "updated_at"])

        log_admin_action(
            admin=admin_user,
            action=action_map[target_status],
            target_type=f"{provider_type}Profile",
            target_id=profile.id,
            reason=reason,
        )

    return profile, provider_type


def moderate_delete_review(*, admin_user, review, reason):
    cleaned_reason = (reason or "").strip()
    if not cleaned_reason:
        raise ValidationError({"reason": "A moderation reason is required to delete a review."})

    with transaction.atomic():
        provider_type = review.provider_type
        provider_id = (
            review.depanneur_id
            if provider_type == ProviderType.DEPANNEUR
            else review.mechanic_id
        )
        review_id = review.id
        metadata = {
            "service_request_id": str(review.service_request_id),
            "driver_id": str(review.driver_id),
            "provider_type": provider_type,
            "provider_id": str(provider_id),
            "rating": review.rating,
        }
        review.delete()
        recalculate_provider_rating(
            provider_type=provider_type,
            provider_id=provider_id,
        )
        log_admin_action(
            admin=admin_user,
            action=AdminAction.REVIEW_DELETED,
            target_type="Review",
            target_id=review_id,
            reason=cleaned_reason,
            metadata=metadata,
        )

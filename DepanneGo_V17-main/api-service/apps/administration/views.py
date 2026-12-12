from datetime import datetime, time

from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.common.choices import ApprovalStatus
from apps.depanneurs.models import DepanneurProfile
from apps.mechanics.models import MechanicProfile
from apps.reviews.models import Review
from apps.service_requests.choices import ProviderType
from apps.service_requests.models import ServiceRequest

from .permissions import IsStrictAdmin
from .serializers import (
    AdminProfessionalDetailSerializer,
    AdminReviewSerializer,
    AdminServiceRequestDetailSerializer,
    AdminServiceRequestListSerializer,
    AdminUserDetailSerializer,
    AdminUserListSerializer,
    AdminUserStatusUpdateSerializer,
    PendingProfessionalSerializer,
)
from .services import (
    get_dashboard_activity,
    get_dashboard_stats,
    get_professional_by_id,
    moderate_delete_review,
    set_user_active_status,
    update_professional_approval,
)


class AdminPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


def _parse_bool_param(value, param_name):
    lowered = value.strip().lower()
    if lowered in ("true", "1", "yes"):
        return True
    if lowered in ("false", "0", "no"):
        return False
    raise ValidationError({param_name: f"Invalid boolean value for {param_name}."})


def _parse_optional_date(value, param_name):
    parsed = parse_date(value)
    if parsed is None:
        raise ValidationError({param_name: "Invalid date format. Use YYYY-MM-DD."})
    return parsed


def _serialize_professional(profile, provider_type, serializer_cls=PendingProfessionalSerializer):
    profile.provider_type = provider_type
    return serializer_cls(profile).data


class AdminDashboardStatsView(APIView):
    permission_classes = [IsStrictAdmin]

    def get(self, request):
        return Response(get_dashboard_stats(), status=status.HTTP_200_OK)


class AdminDashboardActivityView(APIView):
    permission_classes = [IsStrictAdmin]

    def get(self, request):
        data = get_dashboard_activity(
            period=request.query_params.get("period", "day"),
            date_from_str=request.query_params.get("date_from"),
            date_to_str=request.query_params.get("date_to"),
        )
        return Response(data, status=status.HTTP_200_OK)


class AdminUserListView(APIView):
    permission_classes = [IsStrictAdmin]

    def get(self, request):
        qs = User.objects.all().order_by("-date_joined")

        search = request.query_params.get("search", "").strip()
        if search:
            qs = qs.filter(
                Q(email__icontains=search)
                | Q(full_name__icontains=search)
                | Q(phone__icontains=search)
            )

        role = request.query_params.get("role", "").strip().upper()
        if role:
            if role not in User.Role.values:
                raise ValidationError({"role": "Invalid user role filter."})
            qs = qs.filter(role=role)

        is_active = request.query_params.get("is_active")
        if is_active is not None and is_active != "":
            qs = qs.filter(is_active=_parse_bool_param(is_active, "is_active"))

        paginator = AdminPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = AdminUserListSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class AdminUserDetailView(APIView):
    permission_classes = [IsStrictAdmin]

    def get(self, request, id):
        user = get_object_or_404(User, id=id)
        return Response(
            AdminUserDetailSerializer(user).data,
            status=status.HTTP_200_OK,
        )


class AdminUserStatusUpdateView(APIView):
    permission_classes = [IsStrictAdmin]

    def patch(self, request, id):
        target_user = get_object_or_404(User, id=id)
        serializer = AdminUserStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        updated_user = set_user_active_status(
            admin_user=request.user,
            target_user=target_user,
            is_active=serializer.validated_data["is_active"],
            reason=serializer.validated_data.get("reason", ""),
        )
        return Response(
            AdminUserDetailSerializer(updated_user).data,
            status=status.HTTP_200_OK,
        )


class AdminProfessionalListView(APIView):
    permission_classes = [IsStrictAdmin]

    def get(self, request):
        provider_type = request.query_params.get("provider_type", "").strip().upper()
        approval_status = request.query_params.get("approval_status", "").strip().upper()
        is_active_param = request.query_params.get("is_active")
        search = request.query_params.get("search", "").strip()

        if provider_type and provider_type not in ProviderType.values:
            raise ValidationError({"provider_type": "Invalid provider_type filter."})
        if approval_status and approval_status not in ApprovalStatus.values:
            raise ValidationError({"approval_status": "Invalid approval_status filter."})

        is_active_filter = (
            _parse_bool_param(is_active_param, "is_active")
            if is_active_param is not None and is_active_param != ""
            else None
        )

        def _filter_qs(qs):
            if approval_status:
                qs = qs.filter(approval_status=approval_status)
            if is_active_filter is not None:
                qs = qs.filter(user__is_active=is_active_filter)
            if search:
                qs = qs.filter(
                    Q(business_name__icontains=search)
                    | Q(user__email__icontains=search)
                    | Q(user__full_name__icontains=search)
                    | Q(phone__icontains=search)
                    | Q(city__icontains=search)
                    | Q(commune__icontains=search)
                )
            return qs

        items = []
        if not provider_type or provider_type == ProviderType.DEPANNEUR:
            dep_qs = _filter_qs(DepanneurProfile.objects.select_related("user").all())
            items.extend(
                _serialize_professional(profile, ProviderType.DEPANNEUR)
                for profile in dep_qs
            )
        if not provider_type or provider_type == ProviderType.MECHANIC:
            mech_qs = _filter_qs(MechanicProfile.objects.select_related("user").all())
            items.extend(
                _serialize_professional(profile, ProviderType.MECHANIC)
                for profile in mech_qs
            )

        items.sort(key=lambda item: item["created_at"], reverse=True)
        paginator = AdminPagination()
        page = paginator.paginate_queryset(items, request, view=self)
        return paginator.get_paginated_response(page)


class AdminProfessionalDetailView(APIView):
    permission_classes = [IsStrictAdmin]

    def get(self, request, id):
        profile, provider_type = get_professional_by_id(id)
        return Response(
            _serialize_professional(
                profile,
                provider_type,
                serializer_cls=AdminProfessionalDetailSerializer,
            ),
            status=status.HTTP_200_OK,
        )


class PendingProfessionalsListView(APIView):
    permission_classes = [IsStrictAdmin]

    def get(self, request):
        pending_depanneurs = DepanneurProfile.objects.select_related("user").filter(
            approval_status=ApprovalStatus.PENDING
        )
        pending_mechanics = MechanicProfile.objects.select_related("user").filter(
            approval_status=ApprovalStatus.PENDING
        )

        items = [
            _serialize_professional(profile, ProviderType.DEPANNEUR)
            for profile in pending_depanneurs
        ] + [
            _serialize_professional(profile, ProviderType.MECHANIC)
            for profile in pending_mechanics
        ]
        items.sort(key=lambda item: item["created_at"], reverse=True)

        return Response(
            {"count": len(items), "results": items},
            status=status.HTTP_200_OK,
        )


class BaseProfessionalStatusActionView(APIView):
    permission_classes = [IsStrictAdmin]
    target_status = None

    def post(self, request, id):
        profile, provider_type = update_professional_approval(
            admin_user=request.user,
            professional_id=id,
            target_status=self.target_status,
            reason=request.data.get("reason", ""),
        )
        return Response(
            _serialize_professional(profile, provider_type),
            status=status.HTTP_200_OK,
        )


class ApproveProfessionalView(BaseProfessionalStatusActionView):
    target_status = ApprovalStatus.APPROVED


class RejectProfessionalView(BaseProfessionalStatusActionView):
    target_status = ApprovalStatus.REJECTED


class SuspendProfessionalView(BaseProfessionalStatusActionView):
    target_status = ApprovalStatus.SUSPENDED


class AdminServiceRequestListView(APIView):
    permission_classes = [IsStrictAdmin]

    def get(self, request):
        qs = ServiceRequest.objects.select_related(
            "driver", "depanneur__user", "mechanic__user"
        ).order_by("-created_at")

        status_param = request.query_params.get("status", "").strip().upper()
        if status_param:
            qs = qs.filter(status=status_param)

        provider_type = request.query_params.get("provider_type", "").strip().upper()
        if provider_type:
            qs = qs.filter(provider_type=provider_type)

        request_mode = request.query_params.get("request_mode", "").strip().upper()
        if request_mode:
            qs = qs.filter(request_mode=request_mode)

        driver = request.query_params.get("driver", "").strip()
        if driver:
            qs = qs.filter(Q(driver__id=driver) if "-" in driver else Q(driver__email__icontains=driver))

        provider = request.query_params.get("provider", "").strip()
        if provider:
            qs = qs.filter(Q(depanneur__id=provider) | Q(mechanic__id=provider))

        reference_code = request.query_params.get("reference_code", "").strip()
        if reference_code:
            qs = qs.filter(reference_code__icontains=reference_code)

        tz = timezone.get_current_timezone()
        date_from_str = request.query_params.get("date_from")
        if date_from_str:
            d_from = _parse_optional_date(date_from_str, "date_from")
            qs = qs.filter(
                created_at__gte=timezone.make_aware(datetime.combine(d_from, time.min), tz)
            )
        date_to_str = request.query_params.get("date_to")
        if date_to_str:
            d_to = _parse_optional_date(date_to_str, "date_to")
            qs = qs.filter(
                created_at__lte=timezone.make_aware(datetime.combine(d_to, time.max), tz)
            )

        paginator = AdminPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = AdminServiceRequestListSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class AdminServiceRequestDetailView(APIView):
    permission_classes = [IsStrictAdmin]

    def get(self, request, id):
        service_request = get_object_or_404(
            ServiceRequest.objects.select_related(
                "driver", "depanneur__user", "mechanic__user"
            ).prefetch_related("tracking_events"),
            id=id,
        )
        return Response(
            AdminServiceRequestDetailSerializer(service_request).data,
            status=status.HTTP_200_OK,
        )


class AdminReviewListView(APIView):
    permission_classes = [IsStrictAdmin]

    def get(self, request):
        qs = Review.objects.select_related(
            "service_request", "driver", "depanneur", "mechanic"
        ).order_by("-created_at")

        provider_type = request.query_params.get("provider_type", "").strip().upper()
        if provider_type:
            qs = qs.filter(provider_type=provider_type)

        rating = request.query_params.get("rating", "").strip()
        if rating:
            try:
                qs = qs.filter(rating=int(rating))
            except ValueError:
                raise ValidationError({"rating": "Invalid rating filter."})

        search = request.query_params.get("search", "").strip()
        if search:
            qs = qs.filter(
                Q(comment__icontains=search)
                | Q(driver__email__icontains=search)
                | Q(service_request__reference_code__icontains=search)
            )

        tz = timezone.get_current_timezone()
        date_from_str = request.query_params.get("date_from")
        if date_from_str:
            d_from = _parse_optional_date(date_from_str, "date_from")
            qs = qs.filter(
                created_at__gte=timezone.make_aware(datetime.combine(d_from, time.min), tz)
            )
        date_to_str = request.query_params.get("date_to")
        if date_to_str:
            d_to = _parse_optional_date(date_to_str, "date_to")
            qs = qs.filter(
                created_at__lte=timezone.make_aware(datetime.combine(d_to, time.max), tz)
            )

        paginator = AdminPagination()
        page = paginator.paginate_queryset(qs, request, view=self)
        serializer = AdminReviewSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class AdminReviewDetailDeleteView(APIView):
    permission_classes = [IsStrictAdmin]

    def get(self, request, id):
        review = get_object_or_404(
            Review.objects.select_related("service_request", "driver"),
            id=id,
        )
        return Response(AdminReviewSerializer(review).data, status=status.HTTP_200_OK)

    def delete(self, request, id):
        review = get_object_or_404(Review, id=id)
        reason = request.data.get("reason") or request.query_params.get("reason", "")
        moderate_delete_review(
            admin_user=request.user,
            review=review,
            reason=reason,
        )
        return Response(status=status.HTTP_204_NO_CONTENT)

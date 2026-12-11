from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsDriver
from apps.common.choices import ApprovalStatus
from apps.depanneurs.models import DepanneurProfile
from apps.mechanics.models import MechanicProfile

from .models import Review
from .serializers import ReviewCreateSerializer, ReviewSerializer
from .services import create_review


class ReviewPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class ReviewCreateView(APIView):
    permission_classes = [IsDriver]

    def post(self, request):
        serializer = ReviewCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review = create_review(
            service_request_id=serializer.validated_data["service_request_id"],
            driver=request.user,
            rating=serializer.validated_data["rating"],
            comment=serializer.validated_data.get("comment", ""),
        )
        return Response(
            ReviewSerializer(review).data,
            status=status.HTTP_201_CREATED,
        )


class DriverMyReviewsView(APIView):
    permission_classes = [IsDriver]

    def get(self, request):
        reviews = (
            Review.objects.select_related("service_request", "driver")
            .filter(driver=request.user)
            .order_by("-created_at")
        )
        paginator = ReviewPagination()
        page = paginator.paginate_queryset(reviews, request, view=self)
        serializer = ReviewSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class ProviderReviewsListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, provider_id):
        depanneur = DepanneurProfile.objects.filter(
            id=provider_id,
            approval_status=ApprovalStatus.APPROVED,
            user__is_active=True,
        ).first()
        if depanneur is not None:
            reviews = (
                Review.objects.select_related("service_request", "driver")
                .filter(depanneur=depanneur)
                .order_by("-created_at")
            )
        else:
            mechanic = MechanicProfile.objects.filter(
                id=provider_id,
                approval_status=ApprovalStatus.APPROVED,
                user__is_active=True,
            ).first()
            if mechanic is None:
                raise NotFound("Approved provider not found.")
            reviews = (
                Review.objects.select_related("service_request", "driver")
                .filter(mechanic=mechanic)
                .order_by("-created_at")
            )

        paginator = ReviewPagination()
        page = paginator.paginate_queryset(reviews, request, view=self)
        serializer = ReviewSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class ReviewDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, id):
        review = get_object_or_404(
            Review.objects.select_related(
                "service_request", "driver", "depanneur", "mechanic"
            ).filter(
                Q(depanneur__approval_status=ApprovalStatus.APPROVED)
                | Q(mechanic__approval_status=ApprovalStatus.APPROVED)
            ),
            id=id,
        )
        return Response(ReviewSerializer(review).data, status=status.HTTP_200_OK)

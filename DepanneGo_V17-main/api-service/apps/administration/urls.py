from django.urls import path

from .views import (
    AdminDashboardActivityView,
    AdminDashboardStatsView,
    AdminProfessionalDetailView,
    AdminProfessionalListView,
    AdminReviewDetailDeleteView,
    AdminReviewListView,
    AdminServiceRequestDetailView,
    AdminServiceRequestListView,
    AdminUserDetailView,
    AdminUserListView,
    AdminUserStatusUpdateView,
    ApproveProfessionalView,
    PendingProfessionalsListView,
    RejectProfessionalView,
    SuspendProfessionalView,
)

app_name = "administration"

urlpatterns = [
    path(
        "dashboard/stats/",
        AdminDashboardStatsView.as_view(),
        name="dashboard-stats",
    ),
    path(
        "dashboard/activity/",
        AdminDashboardActivityView.as_view(),
        name="dashboard-activity",
    ),
    path("users/", AdminUserListView.as_view(), name="admin-user-list"),
    path("users/<uuid:id>/", AdminUserDetailView.as_view(), name="admin-user-detail"),
    path(
        "users/<uuid:id>/status/",
        AdminUserStatusUpdateView.as_view(),
        name="admin-user-status",
    ),
    path(
        "professionals/",
        AdminProfessionalListView.as_view(),
        name="admin-professional-list",
    ),
    path(
        "professionals/pending/",
        PendingProfessionalsListView.as_view(),
        name="pending-professionals",
    ),
    path(
        "professionals/<uuid:id>/",
        AdminProfessionalDetailView.as_view(),
        name="admin-professional-detail",
    ),
    path(
        "professionals/<uuid:id>/approve/",
        ApproveProfessionalView.as_view(),
        name="approve-professional",
    ),
    path(
        "professionals/<uuid:id>/reject/",
        RejectProfessionalView.as_view(),
        name="reject-professional",
    ),
    path(
        "professionals/<uuid:id>/suspend/",
        SuspendProfessionalView.as_view(),
        name="suspend-professional",
    ),
    path(
        "requests/",
        AdminServiceRequestListView.as_view(),
        name="admin-request-list",
    ),
    path(
        "requests/<uuid:id>/",
        AdminServiceRequestDetailView.as_view(),
        name="admin-request-detail",
    ),
    path("reviews/", AdminReviewListView.as_view(), name="admin-review-list"),
    path(
        "reviews/<uuid:id>/",
        AdminReviewDetailDeleteView.as_view(),
        name="admin-review-detail",
    ),
]

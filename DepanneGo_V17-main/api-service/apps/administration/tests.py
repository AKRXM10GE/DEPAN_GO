from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch
import urllib.error

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.common.choices import ApprovalStatus
from apps.depanneurs.models import DepanneurProfile
from apps.events.models import OutboxEvent
from apps.mechanics.models import MechanicProfile
from apps.messaging.models import Conversation
from apps.messaging.services import send_message
from apps.reviews.models import Review
from apps.reviews.services import create_review
from apps.service_requests.choices import ProblemType, ProviderType, RequestStatus
from apps.service_requests.services import create_service_request, transition_request_status

from .choices import AdminAction
from .models import AdminAuditLog

User = get_user_model()


@override_settings(ALLOWED_HOSTS=["localhost", "127.0.0.1", "testserver"])
class AdminDashboardAndManagementTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_superuser(
            email="admin@example.com",
            password="StrongPassword123!",
            full_name="Platform Admin",
            phone="+213555000000",
        )
        self.driver = User.objects.create_user(
            email="driver@example.com",
            password="StrongPassword123!",
            full_name="Driver One",
            phone="+213555111111",
            role=User.Role.DRIVER,
        )
        self.inactive_driver = User.objects.create_user(
            email="inactive_drv@example.com",
            password="StrongPassword123!",
            full_name="Inactive Driver",
            phone="+213555222222",
            role=User.Role.DRIVER,
            is_active=False,
        )
        self.dep_user = User.objects.create_user(
            email="dep@example.com",
            password="StrongPassword123!",
            full_name="Depanneur One",
            phone="+213555333333",
            role=User.Role.DEPANNEUR,
        )
        self.mech_user = User.objects.create_user(
            email="mech@example.com",
            password="StrongPassword123!",
            full_name="Mechanic One",
            phone="+213555444444",
            role=User.Role.MECHANIC,
        )
        self.staff_non_admin = User.objects.create_user(
            email="staff_driver@example.com",
            password="StrongPassword123!",
            full_name="Staff Driver",
            role=User.Role.DRIVER,
            is_staff=True,
        )

        self.dep_profile = DepanneurProfile.objects.create(
            user=self.dep_user,
            business_name="Algiers Tow",
            city="Algiers",
            approval_status=ApprovalStatus.APPROVED,
            is_available=True,
            is_online=True,
            allows_direct_request=True,
        )
        self.mech_profile = MechanicProfile.objects.create(
            user=self.mech_user,
            business_name="Oran Garage",
            city="Oran",
            approval_status=ApprovalStatus.PENDING,
            is_available=True,
            is_online=True,
            allows_direct_request=True,
        )

        with self.captureOnCommitCallbacks(execute=True):
            self.req = create_service_request(
                driver=self.driver,
                provider_type=ProviderType.DEPANNEUR,
                provider_id=self.dep_profile.id,
                problem_type=ProblemType.TIRE,
                vehicle_label="Clio",
                issue_description="Flat tire",
                pickup_latitude=Decimal("36.750000"),
                pickup_longitude=Decimal("3.050000"),
            )
            transition_request_status(
                service_request_id=self.req.id,
                actor_user=self.dep_user,
                new_status=RequestStatus.ACCEPTED,
            )
            transition_request_status(
                service_request_id=self.req.id,
                actor_user=self.dep_user,
                new_status=RequestStatus.EN_ROUTE,
            )
            transition_request_status(
                service_request_id=self.req.id,
                actor_user=self.dep_user,
                new_status=RequestStatus.COMPLETED,
            )
            conv = Conversation.objects.get(service_request=self.req)
            send_message(conversation=conv, sender=self.driver, content="Thank you!")

        self.review = create_review(
            service_request_id=self.req.id,
            driver=self.driver,
            rating=5,
            comment="Great service!",
        )

    def test_security_non_admin_denied_on_all_admin_endpoints(self):
        endpoints = [
            ("get", "/api/v1/admin/dashboard/stats/"),
            ("get", "/api/v1/admin/dashboard/activity/"),
            ("get", "/api/v1/admin/users/"),
            ("get", f"/api/v1/admin/users/{self.driver.id}/"),
            ("patch", f"/api/v1/admin/users/{self.driver.id}/status/"),
            ("get", "/api/v1/admin/professionals/"),
            ("get", f"/api/v1/admin/professionals/{self.dep_profile.id}/"),
            ("get", "/api/v1/admin/requests/"),
            ("get", f"/api/v1/admin/requests/{self.req.id}/"),
            ("get", "/api/v1/admin/reviews/"),
            ("delete", f"/api/v1/admin/reviews/{self.review.id}/"),
        ]

        # Anonymous -> 401
        for method, url in endpoints:
            resp = getattr(self.client, method)(url)
            self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

        # DRIVER, DEPANNEUR, MECHANIC, and is_staff=True non-ADMIN -> 403
        for user in (self.driver, self.dep_user, self.mech_user, self.staff_non_admin):
            self.client.force_authenticate(user=user)
            for method, url in endpoints:
                resp = getattr(self.client, method)(url)
                self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_dashboard_stats_and_activity_analytics(self):
        self.client.force_authenticate(user=self.admin)

        with patch(
            "apps.administration.services.fetch_notification_stats",
            return_value={"total_notifications": 4, "unread_notifications": 2},
        ):
            stats_resp = self.client.get("/api/v1/admin/dashboard/stats/")
        self.assertEqual(stats_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(stats_resp.data["users"]["total_users"], 6)
        self.assertEqual(stats_resp.data["users"]["active_users"], 5)
        self.assertEqual(stats_resp.data["users"]["inactive_users"], 1)
        self.assertEqual(stats_resp.data["providers"]["approved_depanneurs"], 1)
        self.assertEqual(stats_resp.data["providers"]["pending_mechanics"], 1)
        self.assertEqual(stats_resp.data["service_requests"]["completed_requests"], 1)
        self.assertEqual(stats_resp.data["reviews"]["total_reviews"], 1)
        self.assertEqual(stats_resp.data["reviews"]["average_platform_rating"], "5.00")
        self.assertEqual(stats_resp.data["messaging"]["total_conversations"], 1)
        self.assertEqual(stats_resp.data["messaging"]["total_messages"], 1)
        self.assertEqual(stats_resp.data["notifications"]["total_notifications"], 4)
        self.assertEqual(stats_resp.data["notifications"]["unread_notifications"], 2)

        # Fallback when notification-service is down/unreachable
        with patch(
            "apps.administration.services.urllib.request.urlopen",
            side_effect=urllib.error.URLError("Connection refused"),
        ):
            fallback_resp = self.client.get("/api/v1/admin/dashboard/stats/")
        self.assertEqual(fallback_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(fallback_resp.data["notifications"]["total_notifications"], 0)
        self.assertFalse(fallback_resp.data["notifications"]["available"])

        today = timezone.localdate()
        activity_resp = self.client.get(
            f"/api/v1/admin/dashboard/activity/?period=day&date_from={today - timedelta(days=7)}&date_to={today}"
        )
        self.assertEqual(activity_resp.status_code, status.HTTP_200_OK)
        self.assertFalse(activity_resp.data["revenue"]["available"])
        self.assertTrue(len(activity_resp.data["requests_created"]) >= 1)

        # Invalid date filters rejected
        self.assertEqual(
            self.client.get("/api/v1/admin/dashboard/activity/?period=invalid").status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.get(
                f"/api/v1/admin/dashboard/activity/?date_from={today}&date_to={today - timedelta(days=2)}"
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_user_management_search_filter_and_status_toggle(self):
        self.client.force_authenticate(user=self.admin)

        list_resp = self.client.get("/api/v1/admin/users/?role=DRIVER&is_active=true&search=Driver")
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(list_resp.data["count"], 2)

        detail_resp = self.client.get(f"/api/v1/admin/users/{self.dep_user.id}/")
        self.assertEqual(detail_resp.status_code, status.HTTP_200_OK)
        self.assertNotIn("password", detail_resp.data)
        self.assertEqual(detail_resp.data["profile"]["business_name"], "Algiers Tow")

        # Admin cannot deactivate self
        self_deact = self.client.patch(
            f"/api/v1/admin/users/{self.admin.id}/status/",
            {"is_active": False},
            format="json",
        )
        self.assertEqual(self_deact.status_code, status.HTTP_400_BAD_REQUEST)

        # Deactivate and reactivate driver; role escalation ignored
        with patch("apps.events.publisher.publish_to_rabbitmq"):
            with self.captureOnCommitCallbacks(execute=True):
                deact = self.client.patch(
                    f"/api/v1/admin/users/{self.driver.id}/status/",
                    {"is_active": False, "role": User.Role.ADMIN, "reason": "Policy check"},
                    format="json",
                )
        self.assertEqual(deact.status_code, status.HTTP_200_OK)
        self.assertFalse(deact.data["is_active"])
        self.assertEqual(deact.data["role"], User.Role.DRIVER)

        deact_event = OutboxEvent.objects.filter(
            routing_key="user.status_changed",
            payload__user_id=str(self.driver.id),
            payload__is_active=False,
        ).first()
        self.assertIsNotNone(deact_event)
        self.assertIn("updated_at", deact_event.payload)
        self.assertIn("event_id", deact_event.payload)

        with patch("apps.events.publisher.publish_to_rabbitmq"):
            with self.captureOnCommitCallbacks(execute=True):
                react = self.client.patch(
                    f"/api/v1/admin/users/{self.driver.id}/status/",
                    {"is_active": True, "reason": "Cleared"},
                    format="json",
                )
        self.assertEqual(react.status_code, status.HTTP_200_OK)
        self.assertTrue(react.data["is_active"])
        self.assertTrue(
            OutboxEvent.objects.filter(
                routing_key="user.status_changed",
                payload__user_id=str(self.driver.id),
                payload__is_active=True,
            ).exists()
        )

    def test_professional_management_and_inactive_approval_rejection(self):
        self.client.force_authenticate(user=self.admin)

        list_resp = self.client.get(
            "/api/v1/admin/professionals/?provider_type=MECHANIC&approval_status=PENDING"
        )
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(list_resp.data["count"], 1)

        detail_resp = self.client.get(
            f"/api/v1/admin/professionals/{self.mech_profile.id}/"
        )
        self.assertEqual(detail_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_resp.data["business_name"], "Oran Garage")

        # Inactive user cannot be approved
        self.mech_user.is_active = False
        self.mech_user.save(update_fields=["is_active"])
        bad_approve = self.client.post(
            f"/api/v1/admin/professionals/{self.mech_profile.id}/approve/"
        )
        self.assertEqual(bad_approve.status_code, status.HTTP_400_BAD_REQUEST)

        # Reactivate and approve, then suspend, then reject
        self.mech_user.is_active = True
        self.mech_user.save(update_fields=["is_active"])
        self.assertEqual(
            self.client.post(
                f"/api/v1/admin/professionals/{self.mech_profile.id}/approve/"
            ).data["approval_status"],
            ApprovalStatus.APPROVED,
        )
        self.assertEqual(
            self.client.post(
                f"/api/v1/admin/professionals/{self.mech_profile.id}/suspend/"
            ).data["approval_status"],
            ApprovalStatus.SUSPENDED,
        )
        self.assertEqual(
            self.client.post(
                f"/api/v1/admin/professionals/{self.mech_profile.id}/reject/"
            ).data["approval_status"],
            ApprovalStatus.REJECTED,
        )

    def test_admin_service_requests_and_review_moderation(self):
        self.client.force_authenticate(user=self.admin)

        req_list = self.client.get(
            f"/api/v1/admin/requests/?status=COMPLETED&reference_code={self.req.reference_code}"
        )
        self.assertEqual(req_list.status_code, status.HTTP_200_OK)
        self.assertEqual(req_list.data["count"], 1)

        req_detail = self.client.get(f"/api/v1/admin/requests/{self.req.id}/")
        self.assertEqual(req_detail.status_code, status.HTTP_200_OK)
        self.assertEqual(len(req_detail.data["tracking_timeline"]), 4)

        rev_list = self.client.get("/api/v1/admin/reviews/?rating=5")
        self.assertEqual(rev_list.status_code, status.HTTP_200_OK)
        self.assertEqual(rev_list.data["count"], 1)

        # Deletion without reason rejected
        no_reason = self.client.delete(f"/api/v1/admin/reviews/{self.review.id}/")
        self.assertEqual(no_reason.status_code, status.HTTP_400_BAD_REQUEST)

        # Deletion with reason succeeds, recalculates provider rating, and logs audit
        with_reason = self.client.delete(
            f"/api/v1/admin/reviews/{self.review.id}/",
            {"reason": "Spam content"},
            format="json",
        )
        self.assertEqual(with_reason.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Review.objects.filter(id=self.review.id).exists())

        self.dep_profile.refresh_from_db()
        self.assertEqual(self.dep_profile.total_reviews, 0)
        self.assertEqual(self.dep_profile.rating_average, Decimal("0.00"))
        self.assertTrue(
            AdminAuditLog.objects.filter(
                action=AdminAction.REVIEW_DELETED,
                target_id=self.review.id,
            ).exists()
        )

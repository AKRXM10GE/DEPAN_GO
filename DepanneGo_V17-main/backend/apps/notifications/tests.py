from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.common.choices import ApprovalStatus
from apps.depanneurs.models import DepanneurProfile
from apps.messaging.models import Conversation
from apps.service_requests.choices import ProblemType, ProviderType, RequestStatus
from apps.service_requests.services import create_service_request, transition_request_status

from .choices import NotificationType
from .models import Notification
from .services import notify_request_created

User = get_user_model()


@override_settings(ALLOWED_HOSTS=["localhost", "127.0.0.1", "testserver"])
class NotificationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.driver = User.objects.create_user(
            email="drv_notif@example.com",
            password="StrongPassword123!",
            full_name="Driver Notif",
            role=User.Role.DRIVER,
        )
        self.other_user = User.objects.create_user(
            email="other_notif@example.com",
            password="StrongPassword123!",
            full_name="Other User",
            role=User.Role.DRIVER,
        )
        self.dep_user = User.objects.create_user(
            email="dep_notif@example.com",
            password="StrongPassword123!",
            full_name="Depanneur Notif",
            role=User.Role.DEPANNEUR,
        )
        self.dep_profile = DepanneurProfile.objects.create(
            user=self.dep_user,
            business_name="Notif Tow",
            approval_status=ApprovalStatus.APPROVED,
            is_available=True,
            is_online=True,
            allows_direct_request=True,
        )

    def test_request_and_message_notifications_and_deduplication(self):
        with self.captureOnCommitCallbacks(execute=True):
            req = create_service_request(
                driver=self.driver,
                provider_type=ProviderType.DEPANNEUR,
                provider_id=self.dep_profile.id,
                problem_type=ProblemType.BATTERY,
                vehicle_label="Ibiza",
                issue_description="Dead battery",
                pickup_latitude=Decimal("36.750000"),
                pickup_longitude=Decimal("3.050000"),
            )

        # Provider notified of REQUEST_CREATED; duplicate call does not duplicate
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.dep_user,
                notification_type=NotificationType.REQUEST_CREATED,
                service_request=req,
            ).count(),
            1,
        )
        notify_request_created(req)
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.dep_user,
                notification_type=NotificationType.REQUEST_CREATED,
                service_request=req,
            ).count(),
            1,
        )

        # Accept -> driver notified
        with self.captureOnCommitCallbacks(execute=True):
            transition_request_status(
                service_request_id=req.id,
                actor_user=self.dep_user,
                new_status=RequestStatus.ACCEPTED,
            )
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.driver,
                notification_type=NotificationType.REQUEST_ACCEPTED,
                service_request=req,
            ).count(),
            1,
        )

        # Status update EN_ROUTE -> driver notified
        with self.captureOnCommitCallbacks(execute=True):
            transition_request_status(
                service_request_id=req.id,
                actor_user=self.dep_user,
                new_status=RequestStatus.EN_ROUTE,
            )
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.driver,
                notification_type=NotificationType.REQUEST_STATUS_UPDATED,
                service_request=req,
            ).count(),
            1,
        )

        # New message -> recipient notified
        conv = Conversation.objects.get(service_request=req)
        self.client.force_authenticate(user=self.driver)
        with self.captureOnCommitCallbacks(execute=True):
            msg_resp = self.client.post(
                f"/api/v1/messaging/conversations/{conv.id}/messages/",
                {"content": "On my way out"},
                format="json",
            )
        self.assertEqual(msg_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.dep_user,
                notification_type=NotificationType.NEW_MESSAGE,
            ).count(),
            1,
        )

    def test_notification_not_created_on_rolled_back_transaction(self):
        with self.captureOnCommitCallbacks(execute=True):
            with patch(
                "apps.service_requests.services.ensure_conversation_for_request",
                side_effect=RuntimeError("Simulated failure"),
            ):
                with self.assertRaises(RuntimeError):
                    create_service_request(
                        driver=self.driver,
                        provider_type=ProviderType.DEPANNEUR,
                        provider_id=self.dep_profile.id,
                        problem_type=ProblemType.FUEL,
                        vehicle_label="Polo",
                        issue_description="Out of fuel",
                        pickup_latitude=Decimal("36.750000"),
                        pickup_longitude=Decimal("3.050000"),
                    )

        self.assertEqual(Notification.objects.count(), 0)

    def test_notification_api_permissions_read_and_delete(self):
        with self.captureOnCommitCallbacks(execute=True):
            req = create_service_request(
                driver=self.driver,
                provider_type=ProviderType.DEPANNEUR,
                provider_id=self.dep_profile.id,
                problem_type=ProblemType.OTHER,
                vehicle_label="Rio",
                issue_description="Help",
                pickup_latitude=Decimal("36.750000"),
                pickup_longitude=Decimal("3.050000"),
            )
            transition_request_status(
                service_request_id=req.id,
                actor_user=self.dep_user,
                new_status=RequestStatus.REFUSED,
            )

        notif = Notification.objects.get(recipient=self.driver)

        # Other user cannot see, read, or delete driver's notification
        self.client.force_authenticate(user=self.other_user)
        self.assertEqual(self.client.get("/api/v1/notifications/").data["count"], 0)
        self.assertEqual(
            self.client.post(f"/api/v1/notifications/{notif.id}/read/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.delete(f"/api/v1/notifications/{notif.id}/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Driver unread count, mark-one-read, mark-all-read, delete
        self.client.force_authenticate(user=self.driver)
        self.assertEqual(
            self.client.get("/api/v1/notifications/unread-count/").data["unread_count"],
            1,
        )
        read_resp = self.client.post(f"/api/v1/notifications/{notif.id}/read/")
        self.assertEqual(read_resp.status_code, status.HTTP_200_OK)
        self.assertTrue(read_resp.data["is_read"])
        self.assertEqual(
            self.client.get("/api/v1/notifications/unread-count/").data["unread_count"],
            0,
        )

        # Create another notification via message and test read-all + delete
        conv = Conversation.objects.get(service_request=req)
        self.client.force_authenticate(user=self.dep_user)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(
                f"/api/v1/messaging/conversations/{conv.id}/messages/",
                {"content": "Sorry, unavailable."},
                format="json",
            )

        self.client.force_authenticate(user=self.driver)
        self.assertEqual(
            self.client.get("/api/v1/notifications/unread-count/").data["unread_count"],
            1,
        )
        read_all_resp = self.client.post("/api/v1/notifications/read-all/")
        self.assertEqual(read_all_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(read_all_resp.data["marked_read_count"], 1)
        self.assertEqual(
            self.client.get("/api/v1/notifications/unread-count/").data["unread_count"],
            0,
        )

        del_resp = self.client.delete(f"/api/v1/notifications/{notif.id}/")
        self.assertEqual(del_resp.status_code, status.HTTP_204_NO_CONTENT)

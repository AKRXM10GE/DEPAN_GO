from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.common.choices import ApprovalStatus
from apps.depanneurs.models import DepanneurProfile
from apps.mechanics.models import MechanicProfile
from apps.service_requests.choices import ProblemType, ProviderType
from apps.service_requests.services import create_service_request

from .models import Conversation, Message
from .services import ensure_conversation_for_request, mark_message_read

User = get_user_model()


@override_settings(ALLOWED_HOSTS=["localhost", "127.0.0.1", "testserver"])
class MessagingTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.driver = User.objects.create_user(
            email="drv_msg@example.com",
            password="StrongPassword123!",
            full_name="Driver Msg",
            role=User.Role.DRIVER,
        )
        self.other_driver = User.objects.create_user(
            email="other_drv_msg@example.com",
            password="StrongPassword123!",
            full_name="Other Driver",
            role=User.Role.DRIVER,
        )
        self.dep_user = User.objects.create_user(
            email="dep_msg@example.com",
            password="StrongPassword123!",
            full_name="Depanneur Msg",
            role=User.Role.DEPANNEUR,
        )
        self.mech_user = User.objects.create_user(
            email="mech_msg@example.com",
            password="StrongPassword123!",
            full_name="Mechanic Msg",
            role=User.Role.MECHANIC,
        )
        self.other_dep_user = User.objects.create_user(
            email="other_dep_msg@example.com",
            password="StrongPassword123!",
            full_name="Other Dep",
            role=User.Role.DEPANNEUR,
        )
        self.admin_user = User.objects.create_superuser(
            email="admin_msg@example.com",
            password="StrongPassword123!",
            full_name="Admin Msg",
        )

        self.dep_profile = DepanneurProfile.objects.create(
            user=self.dep_user,
            business_name="Msg Tow",
            approval_status=ApprovalStatus.APPROVED,
            is_available=True,
            is_online=True,
            allows_direct_request=True,
        )
        self.mech_profile = MechanicProfile.objects.create(
            user=self.mech_user,
            business_name="Msg Garage",
            approval_status=ApprovalStatus.APPROVED,
            is_available=True,
            is_online=True,
            allows_direct_request=True,
        )

        self.dep_request = create_service_request(
            driver=self.driver,
            provider_type=ProviderType.DEPANNEUR,
            provider_id=self.dep_profile.id,
            problem_type=ProblemType.TIRE,
            vehicle_label="Clio",
            issue_description="Flat tire",
            pickup_latitude=Decimal("36.750000"),
            pickup_longitude=Decimal("3.050000"),
        )
        self.mech_request = create_service_request(
            driver=self.driver,
            provider_type=ProviderType.MECHANIC,
            provider_id=self.mech_profile.id,
            problem_type=ProblemType.ENGINE,
            vehicle_label="208",
            issue_description="Engine issue",
            pickup_latitude=Decimal("36.750000"),
            pickup_longitude=Decimal("3.050000"),
        )
        self.dep_conv = Conversation.objects.get(service_request=self.dep_request)
        self.mech_conv = Conversation.objects.get(service_request=self.mech_request)

    def test_conversation_linked_and_duplicate_safe(self):
        self.assertEqual(self.dep_conv.driver, self.driver)
        self.assertEqual(self.dep_conv.provider, self.dep_user)
        self.assertEqual(self.mech_conv.provider, self.mech_user)

        again = ensure_conversation_for_request(self.dep_request)
        self.assertEqual(again.id, self.dep_conv.id)
        self.assertEqual(Conversation.objects.filter(service_request=self.dep_request).count(), 1)

    def test_participant_access_and_unauthorized_rejection(self):
        # Anonymous rejected
        self.assertEqual(
            self.client.get("/api/v1/messaging/conversations/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Driver can access
        self.client.force_authenticate(user=self.driver)
        self.assertEqual(
            self.client.get(f"/api/v1/messaging/conversations/{self.dep_conv.id}/").status_code,
            status.HTTP_200_OK,
        )

        # Assigned depanneur can access
        self.client.force_authenticate(user=self.dep_user)
        self.assertEqual(
            self.client.get(f"/api/v1/messaging/conversations/{self.dep_conv.id}/").status_code,
            status.HTTP_200_OK,
        )

        # Assigned mechanic can access
        self.client.force_authenticate(user=self.mech_user)
        self.assertEqual(
            self.client.get(f"/api/v1/messaging/conversations/{self.mech_conv.id}/").status_code,
            status.HTTP_200_OK,
        )

        # Unrelated driver, unrelated provider, and admin cannot access
        for user in (self.other_driver, self.other_dep_user, self.admin_user):
            self.client.force_authenticate(user=user)
            self.assertEqual(
                self.client.get(f"/api/v1/messaging/conversations/{self.dep_conv.id}/").status_code,
                status.HTTP_403_FORBIDDEN,
            )
            self.assertEqual(
                self.client.post(
                    f"/api/v1/messaging/conversations/{self.dep_conv.id}/messages/",
                    {"content": "Intruder"},
                    format="json",
                ).status_code,
                status.HTTP_403_FORBIDDEN,
            )

    def test_send_message_validation_sender_integrity_and_read_status(self):
        self.client.force_authenticate(user=self.driver)

        # Empty message rejected
        self.assertEqual(
            self.client.post(
                f"/api/v1/messaging/conversations/{self.dep_conv.id}/messages/",
                {"content": "   "},
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Spoofed sender_id ignored; sender is authenticated user
        send_resp = self.client.post(
            f"/api/v1/messaging/conversations/{self.dep_conv.id}/messages/",
            {"content": "Where are you?", "sender_id": str(self.dep_user.id)},
            format="json",
        )
        self.assertEqual(send_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(send_resp.data["sender_id"], str(self.driver.id))

        # Driver cannot mark own sent message as read
        msg = Message.objects.get(id=send_resp.data["id"])
        with self.assertRaises(Exception):
            mark_message_read(message=msg, reader=self.driver)

        # Driver unread count is 0; depanneur unread count is 1
        self.assertEqual(
            self.client.get("/api/v1/messaging/unread-count/").data["unread_count"], 0
        )

        self.client.force_authenticate(user=self.dep_user)
        self.assertEqual(
            self.client.get("/api/v1/messaging/unread-count/").data["unread_count"], 1
        )

        # Retrieving messages does NOT reset read status
        list_resp = self.client.get(
            f"/api/v1/messaging/conversations/{self.dep_conv.id}/messages/"
        )
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertFalse(list_resp.data["results"][0]["is_read"])

        # Mark conversation read
        read_resp = self.client.post(
            f"/api/v1/messaging/conversations/{self.dep_conv.id}/read/"
        )
        self.assertEqual(read_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(read_resp.data["marked_read_count"], 1)
        self.assertEqual(
            self.client.get("/api/v1/messaging/unread-count/").data["unread_count"], 0
        )

    def test_message_pagination(self):
        self.client.force_authenticate(user=self.driver)
        for i in range(25):
            self.client.post(
                f"/api/v1/messaging/conversations/{self.dep_conv.id}/messages/",
                {"content": f"Message {i}"},
                format="json",
            )

        page1 = self.client.get(
            f"/api/v1/messaging/conversations/{self.dep_conv.id}/messages/?page=1"
        )
        self.assertEqual(page1.status_code, status.HTTP_200_OK)
        self.assertEqual(page1.data["count"], 25)
        self.assertEqual(len(page1.data["results"]), 20)

        page2 = self.client.get(
            f"/api/v1/messaging/conversations/{self.dep_conv.id}/messages/?page=2"
        )
        self.assertEqual(page2.status_code, status.HTTP_200_OK)
        self.assertEqual(len(page2.data["results"]), 5)

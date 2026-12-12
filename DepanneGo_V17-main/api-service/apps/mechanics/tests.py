from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.common.choices import ApprovalStatus

from .models import MechanicProfile

User = get_user_model()


@override_settings(ALLOWED_HOSTS=["localhost", "127.0.0.1", "testserver"])
class MechanicProfileTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.mechanic_user = User.objects.create_user(
            email="mech1@example.com",
            password="StrongPassword123!",
            full_name="Mechanic One",
            phone="+213555222000",
            role=User.Role.MECHANIC,
        )
        self.driver_user = User.objects.create_user(
            email="drv1@example.com",
            password="StrongPassword123!",
            full_name="Driver One",
            role=User.Role.DRIVER,
        )
        self.admin_user = User.objects.create_superuser(
            email="admin@example.com",
            password="StrongPassword123!",
            full_name="Admin User",
        )
        self.me_url = "/api/v1/mechanics/me/"
        self.list_url = "/api/v1/mechanics/"

    def test_mechanic_profile_defaults_to_pending_and_enforces_uniqueness_and_role(self):
        profile = MechanicProfile.objects.create(
            user=self.mechanic_user,
            business_name="AutoFix Garage",
            specialty="Engine & Diagnostics",
            experience_years=7,
            city="Oran",
        )
        self.assertEqual(profile.approval_status, ApprovalStatus.PENDING)

        with self.assertRaises(IntegrityError):
            MechanicProfile.objects.create(
                user=self.mechanic_user,
                business_name="Duplicate",
            )

        with self.assertRaises(ValidationError):
            MechanicProfile.objects.create(
                user=self.driver_user,
                business_name="Invalid Role",
            )

    def test_mechanic_cannot_self_approve_and_public_visibility_workflow(self):
        profile = MechanicProfile.objects.create(
            user=self.mechanic_user,
            business_name="AutoFix Oran",
            specialty="Brakes",
        )
        detail_url = f"/api/v1/mechanics/{profile.id}/"

        self.client.force_authenticate(user=self.mechanic_user)
        patch_resp = self.client.patch(
            self.me_url,
            {
                "experience_years": 9,
                "approval_status": ApprovalStatus.APPROVED,
            },
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_resp.data["experience_years"], 9)
        self.assertEqual(patch_resp.data["approval_status"], ApprovalStatus.PENDING)

        self_approve = self.client.post(
            f"/api/v1/admin/professionals/{profile.id}/approve/"
        )
        self.assertEqual(self_approve.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=None)
        self.assertEqual(len(self.client.get(self.list_url).data), 0)
        self.assertEqual(self.client.get(detail_url).status_code, status.HTTP_404_NOT_FOUND)

        self.client.force_authenticate(user=self.admin_user)
        self.assertEqual(
            self.client.post(f"/api/v1/admin/professionals/{profile.id}/approve/").status_code,
            status.HTTP_200_OK,
        )

        self.client.force_authenticate(user=None)
        self.assertEqual(len(self.client.get(self.list_url).data), 1)
        self.assertEqual(self.client.get(detail_url).status_code, status.HTTP_200_OK)

        self.client.force_authenticate(user=self.admin_user)
        self.client.post(f"/api/v1/admin/professionals/{profile.id}/reject/")
        self.client.force_authenticate(user=None)
        self.assertEqual(len(self.client.get(self.list_url).data), 0)

    def test_profile_ownership_protection(self):
        self.client.force_authenticate(user=self.driver_user)
        self.assertEqual(self.client.get(self.me_url).status_code, status.HTTP_403_FORBIDDEN)

    def test_personal_and_professional_phone_are_independent(self):
        profile = MechanicProfile.objects.create(
            user=self.mechanic_user,
            business_name="Garage Phone Test",
            approval_status=ApprovalStatus.APPROVED,
        )
        self.assertEqual(profile.phone, "")
        self.assertEqual(self.mechanic_user.phone, "+213555222000")

        self.client.force_authenticate(user=self.mechanic_user)
        patch_resp = self.client.patch(
            self.me_url,
            {"phone": "+213661887766"},
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_resp.data["phone"], "+213661887766")

        self.mechanic_user.refresh_from_db()
        self.assertEqual(self.mechanic_user.phone, "+213555222000")

        self.client.force_authenticate(user=None)
        public_resp = self.client.get(f"/api/v1/mechanics/{profile.id}/")
        self.assertEqual(public_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(public_resp.data["phone"], "+213661887766")

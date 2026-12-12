from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.common.choices import ApprovalStatus

from .models import DepanneurProfile

User = get_user_model()


@override_settings(ALLOWED_HOSTS=["localhost", "127.0.0.1", "testserver"])
class DepanneurProfileTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.depanneur_user = User.objects.create_user(
            email="dep1@example.com",
            password="StrongPassword123!",
            full_name="Depanneur One",
            phone="+213555111000",
            role=User.Role.DEPANNEUR,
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
        self.me_url = "/api/v1/depanneurs/me/"
        self.list_url = "/api/v1/depanneurs/"

    def test_depanneur_profile_defaults_to_pending_and_enforces_uniqueness_and_role(self):
        profile = DepanneurProfile.objects.create(
            user=self.depanneur_user,
            business_name="SOS Towing Algiers",
            city="Algiers",
            commune="Hydra",
        )
        self.assertEqual(profile.approval_status, ApprovalStatus.PENDING)

        with self.assertRaises(IntegrityError):
            DepanneurProfile.objects.create(
                user=self.depanneur_user,
                business_name="Duplicate",
            )

        with self.assertRaises(ValidationError):
            DepanneurProfile.objects.create(
                user=self.driver_user,
                business_name="Invalid Role",
            )

    def test_depanneur_cannot_approve_self_and_only_admin_can_manage_status(self):
        profile = DepanneurProfile.objects.create(
            user=self.depanneur_user,
            business_name="SOS Towing",
        )

        self.client.force_authenticate(user=self.depanneur_user)
        patch_resp = self.client.patch(
            self.me_url,
            {
                "business_name": "SOS Towing Updated",
                "approval_status": ApprovalStatus.APPROVED,
            },
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_resp.data["business_name"], "SOS Towing Updated")
        self.assertEqual(patch_resp.data["approval_status"], ApprovalStatus.PENDING)

        approve_url = f"/api/v1/admin/professionals/{profile.id}/approve/"
        self_approve = self.client.post(approve_url)
        self.assertEqual(self_approve.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.driver_user)
        driver_approve = self.client.post(approve_url)
        self.assertEqual(driver_approve.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.admin_user)
        pending_resp = self.client.get("/api/v1/admin/professionals/pending/")
        self.assertEqual(pending_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(pending_resp.data["count"], 1)

        admin_approve = self.client.post(approve_url)
        self.assertEqual(admin_approve.status_code, status.HTTP_200_OK)
        self.assertEqual(admin_approve.data["approval_status"], ApprovalStatus.APPROVED)

    def test_public_listing_visibility_by_approval_status(self):
        profile = DepanneurProfile.objects.create(
            user=self.depanneur_user,
            business_name="Algiers Tow",
            license_number="LIC-SECRET-99",
            city="Algiers",
        )
        detail_url = f"/api/v1/depanneurs/{profile.id}/"

        # PENDING: hidden
        self.assertEqual(len(self.client.get(self.list_url).data), 0)
        self.assertEqual(self.client.get(detail_url).status_code, status.HTTP_404_NOT_FOUND)

        # APPROVED: visible without private license_number
        self.client.force_authenticate(user=self.admin_user)
        self.client.post(f"/api/v1/admin/professionals/{profile.id}/approve/")
        self.client.force_authenticate(user=None)

        list_resp = self.client.get(self.list_url)
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_resp.data), 1)
        self.assertNotIn("license_number", list_resp.data[0])

        detail_resp = self.client.get(detail_url)
        self.assertEqual(detail_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(detail_resp.data["business_name"], "Algiers Tow")

        # SUSPENDED: hidden
        self.client.force_authenticate(user=self.admin_user)
        self.client.post(f"/api/v1/admin/professionals/{profile.id}/suspend/")
        self.client.force_authenticate(user=None)
        self.assertEqual(len(self.client.get(self.list_url).data), 0)
        self.assertEqual(self.client.get(detail_url).status_code, status.HTTP_404_NOT_FOUND)

        # REJECTED: hidden
        self.client.force_authenticate(user=self.admin_user)
        self.client.post(f"/api/v1/admin/professionals/{profile.id}/reject/")
        self.client.force_authenticate(user=None)
        self.assertEqual(len(self.client.get(self.list_url).data), 0)
        self.assertEqual(self.client.get(detail_url).status_code, status.HTTP_404_NOT_FOUND)

    def test_profile_ownership_protection(self):
        self.client.force_authenticate(user=self.driver_user)
        resp = self.client.get(self.me_url)
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_personal_and_professional_phone_are_independent(self):
        profile = DepanneurProfile.objects.create(
            user=self.depanneur_user,
            business_name="SOS Phone Test",
            approval_status=ApprovalStatus.APPROVED,
        )
        self.assertEqual(profile.phone, "")
        self.assertEqual(self.depanneur_user.phone, "+213555111000")

        self.client.force_authenticate(user=self.depanneur_user)
        patch_resp = self.client.patch(
            self.me_url,
            {"phone": "+213770998877"},
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_resp.data["phone"], "+213770998877")

        self.depanneur_user.refresh_from_db()
        self.assertEqual(self.depanneur_user.phone, "+213555111000")

        self.client.force_authenticate(user=None)
        public_resp = self.client.get(f"/api/v1/depanneurs/{profile.id}/")
        self.assertEqual(public_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(public_resp.data["phone"], "+213770998877")

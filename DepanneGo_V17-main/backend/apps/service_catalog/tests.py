from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.common.choices import ApprovalStatus
from apps.depanneurs.models import DepanneurProfile
from apps.mechanics.models import MechanicProfile

from .models import ProviderService, ServiceItem

User = get_user_model()


@override_settings(ALLOWED_HOSTS=["localhost", "127.0.0.1", "testserver"])
class ServiceCatalogTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.dep_user = User.objects.create_user(
            email="dep@example.com",
            password="StrongPassword123!",
            full_name="Depanneur",
            role=User.Role.DEPANNEUR,
        )
        self.mech_user = User.objects.create_user(
            email="mech@example.com",
            password="StrongPassword123!",
            full_name="Mechanic",
            role=User.Role.MECHANIC,
        )
        self.dep_profile = DepanneurProfile.objects.create(
            user=self.dep_user,
            business_name="Fast Tow",
            approval_status=ApprovalStatus.APPROVED,
        )
        self.mech_profile = MechanicProfile.objects.create(
            user=self.mech_user,
            business_name="Pending Garage",
            approval_status=ApprovalStatus.PENDING,
        )
        self.active_service = ServiceItem.objects.create(
            name="Flatbed Towing",
            category="TOWING",
            is_active=True,
        )
        self.inactive_service = ServiceItem.objects.create(
            name="Legacy Service",
            category="OTHER",
            is_active=False,
        )

    def test_provider_service_cannot_belong_to_both_provider_types(self):
        with self.assertRaises(ValidationError):
            ProviderService.objects.create(
                provider_type=ProviderService.ProviderType.DEPANNEUR,
                depanneur=self.dep_profile,
                mechanic=self.mech_profile,
                service=self.active_service,
            )

    def test_duplicate_provider_service_prevention(self):
        ProviderService.objects.create(
            provider_type=ProviderService.ProviderType.DEPANNEUR,
            depanneur=self.dep_profile,
            service=self.active_service,
            custom_price=Decimal("3500.00"),
        )
        with self.assertRaises(IntegrityError):
            ProviderService.objects.create(
                provider_type=ProviderService.ProviderType.DEPANNEUR,
                depanneur=self.dep_profile,
                service=self.active_service,
            )

    def test_inactive_services_hidden_from_public_listings(self):
        list_resp = self.client.get("/api/v1/services/")
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_resp.data), 1)
        self.assertEqual(list_resp.data[0]["id"], str(self.active_service.id))

        inactive_detail = self.client.get(f"/api/v1/services/{self.inactive_service.id}/")
        self.assertEqual(inactive_detail.status_code, status.HTTP_404_NOT_FOUND)

    def test_provider_services_endpoint_respects_approval_and_active_status(self):
        ProviderService.objects.create(
            provider_type=ProviderService.ProviderType.DEPANNEUR,
            depanneur=self.dep_profile,
            service=self.active_service,
            custom_price=Decimal("4000.00"),
        )
        ProviderService.objects.create(
            provider_type=ProviderService.ProviderType.DEPANNEUR,
            depanneur=self.dep_profile,
            service=self.inactive_service,
        )
        ProviderService.objects.create(
            provider_type=ProviderService.ProviderType.MECHANIC,
            mechanic=self.mech_profile,
            service=self.active_service,
        )

        # Approved depanneur shows only active services
        dep_resp = self.client.get(f"/api/v1/providers/{self.dep_profile.id}/services/")
        self.assertEqual(dep_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(dep_resp.data), 1)
        self.assertEqual(dep_resp.data[0]["service"]["name"], "Flatbed Towing")

        # Pending mechanic returns 404
        mech_resp = self.client.get(f"/api/v1/providers/{self.mech_profile.id}/services/")
        self.assertEqual(mech_resp.status_code, status.HTTP_404_NOT_FOUND)

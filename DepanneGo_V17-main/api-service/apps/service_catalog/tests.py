from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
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

    def test_service_item_crud_permissions_and_admin_workflow(self):
        admin_user = User.objects.create_superuser(
            email="catalog_admin@example.com",
            password="StrongPassword123!",
            full_name="Catalog Admin",
        )
        driver_user = User.objects.create_user(
            email="catalog_driver@example.com",
            password="StrongPassword123!",
            full_name="Catalog Driver",
            role=User.Role.DRIVER,
        )
        staff_driver = User.objects.create_user(
            email="catalog_staff_driver@example.com",
            password="StrongPassword123!",
            full_name="Staff Non-Admin",
            role=User.Role.DRIVER,
            is_staff=True,
        )

        create_payload = {
            "name": "Battery Jump Start",
            "description": "12V booster jump start",
            "category": "BATTERY",
            "icon": "battery-charging",
            "is_active": True,
        }

        # Anonymous cannot write
        self.assertEqual(
            self.client.post("/api/v1/services/", create_payload, format="json").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/v1/services/{self.active_service.id}/",
                {"name": "Hacked"},
                format="json",
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.delete(f"/api/v1/services/{self.active_service.id}/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Non-admin roles (including is_staff=True non-ADMIN) receive 403
        for user in (driver_user, self.dep_user, self.mech_user, staff_driver):
            self.client.force_authenticate(user=user)
            self.assertEqual(
                self.client.post("/api/v1/services/", create_payload, format="json").status_code,
                status.HTTP_403_FORBIDDEN,
            )
            self.assertEqual(
                self.client.put(
                    f"/api/v1/services/{self.active_service.id}/",
                    create_payload,
                    format="json",
                ).status_code,
                status.HTTP_403_FORBIDDEN,
            )
            self.assertEqual(
                self.client.patch(
                    f"/api/v1/services/{self.active_service.id}/",
                    {"is_active": False},
                    format="json",
                ).status_code,
                status.HTTP_403_FORBIDDEN,
            )
            self.assertEqual(
                self.client.delete(f"/api/v1/services/{self.active_service.id}/").status_code,
                status.HTTP_403_FORBIDDEN,
            )

        # Admin can list all (including inactive), create, retrieve, put, patch, delete
        self.client.force_authenticate(user=admin_user)
        admin_list = self.client.get("/api/v1/services/")
        self.assertEqual(admin_list.status_code, status.HTTP_200_OK)
        self.assertEqual(len(admin_list.data), 2)

        create_resp = self.client.post("/api/v1/services/", create_payload, format="json")
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        created_id = create_resp.data["id"]

        # Duplicate name case-insensitive rejected
        dup_resp = self.client.post(
            "/api/v1/services/",
            {**create_payload, "name": "battery jump start"},
            format="json",
        )
        self.assertEqual(dup_resp.status_code, status.HTTP_400_BAD_REQUEST)

        # PUT full update
        put_resp = self.client.put(
            f"/api/v1/services/{created_id}/",
            {
                "name": "Battery Replacement",
                "description": "Mobile battery replacement",
                "category": "BATTERY",
                "icon": "battery",
                "is_active": False,
            },
            format="json",
        )
        self.assertEqual(put_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(put_resp.data["name"], "Battery Replacement")
        self.assertFalse(put_resp.data["is_active"])

        # Inactive item still visible to admin, hidden from public
        self.assertEqual(
            self.client.get(f"/api/v1/services/{created_id}/").status_code,
            status.HTTP_200_OK,
        )
        self.client.force_authenticate(user=None)
        self.assertEqual(
            self.client.get(f"/api/v1/services/{created_id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # PATCH reactivation and DELETE
        self.client.force_authenticate(user=admin_user)
        patch_resp = self.client.patch(
            f"/api/v1/services/{created_id}/",
            {"is_active": True},
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertTrue(patch_resp.data["is_active"])

        del_resp = self.client.delete(f"/api/v1/services/{created_id}/")
        self.assertEqual(del_resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(ServiceItem.objects.filter(id=created_id).exists())

    def test_seed_services_command_is_idempotent(self):
        out = StringIO()
        call_command("seed_services", stdout=out)
        count_after_first = ServiceItem.objects.count()
        self.assertGreaterEqual(count_after_first, 6)

        call_command("seed_services", stdout=out)
        self.assertEqual(ServiceItem.objects.count(), count_after_first)

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from .models import DriverProfile

User = get_user_model()


@override_settings(ALLOWED_HOSTS=["localhost", "127.0.0.1", "testserver"])
class DriverProfileTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.driver = User.objects.create_user(
            email="driver1@example.com",
            password="StrongPassword123!",
            full_name="Driver One",
            phone="+213555000111",
            role=User.Role.DRIVER,
        )
        self.mechanic = User.objects.create_user(
            email="mech1@example.com",
            password="StrongPassword123!",
            full_name="Mechanic One",
            phone="+213555000222",
            role=User.Role.MECHANIC,
        )
        self.me_url = "/api/v1/drivers/me/"

    def test_driver_profile_creation_and_onetoone_uniqueness(self):
        profile = DriverProfile.objects.create(
            user=self.driver,
            vehicle_type="Sedan",
            vehicle_brand="Renault",
            vehicle_model="Clio",
            vehicle_year=2021,
            vehicle_registration="12345-121-16",
        )
        self.assertEqual(profile.user, self.driver)

        with self.assertRaises(IntegrityError):
            DriverProfile.objects.create(user=self.driver, vehicle_type="SUV")

    def test_non_driver_cannot_own_driver_profile(self):
        with self.assertRaises(ValidationError):
            DriverProfile.objects.create(
                user=self.mechanic,
                vehicle_type="Truck",
            )

    def test_driver_me_endpoint_ownership_and_auth(self):
        unauth_resp = self.client.get(self.me_url)
        self.assertEqual(unauth_resp.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.mechanic)
        forbidden_resp = self.client.get(self.me_url)
        self.assertEqual(forbidden_resp.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.driver)
        get_resp = self.client.get(self.me_url)
        self.assertEqual(get_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(get_resp.data["user_id"], str(self.driver.id))

        patch_resp = self.client.patch(
            self.me_url,
            {
                "vehicle_type": "SUV",
                "vehicle_brand": "Hyundai",
                "vehicle_model": "Tucson",
                "vehicle_year": 2023,
                "vehicle_registration": "00123-123-16",
            },
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_resp.data["vehicle_brand"], "Hyundai")
        self.assertEqual(DriverProfile.objects.filter(user=self.driver).count(), 1)

from types import SimpleNamespace
from unittest.mock import patch

from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient, APIRequestFactory

from apps.common.choices import ApprovalStatus
from apps.depanneurs.models import DepanneurProfile
from apps.drivers.models import DriverProfile
from apps.mechanics.models import MechanicProfile

from .models import User
from .permissions import (
    IsAdmin,
    IsDepanneur,
    IsDriver,
    IsMechanic,
    IsOwnerOrAdmin,
)


@override_settings(ALLOWED_HOSTS=["localhost", "127.0.0.1", "testserver"])
class AuthenticationAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.register_url = "/api/v1/auth/register/"
        self.login_url = "/api/v1/auth/login/"
        self.refresh_url = "/api/v1/auth/token/refresh/"
        self.logout_url = "/api/v1/auth/logout/"
        self.me_url = "/api/v1/auth/me/"

    def _register_payload(self, **overrides):
        data = {
            "email": "driver@example.com",
            "password": "StrongPassword123!",
            "password_confirm": "StrongPassword123!",
            "full_name": "Karim Driver",
            "phone": "+213555000111",
            "role": User.Role.DRIVER,
        }
        data.update(overrides)
        return data

    def test_health_endpoint_still_works(self):
        response = self.client.get("/api/v1/health/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_public_registration_supported_roles(self):
        for role in (User.Role.DRIVER, User.Role.DEPANNEUR, User.Role.MECHANIC):
            email = f"{role.lower()}@example.com"
            response = self.client.post(
                self.register_url,
                self._register_payload(email=email, role=role),
                format="json",
            )
            self.assertEqual(response.status_code, status.HTTP_201_CREATED)
            self.assertIn("access", response.data)
            self.assertIn("refresh", response.data)
            self.assertEqual(response.data["user"]["email"], email)
            self.assertEqual(response.data["user"]["role"], role)

            user = User.objects.get(email=email)
            self.assertNotEqual(user.password, "StrongPassword123!")
            self.assertTrue(user.check_password("StrongPassword123!"))

    def test_registration_rejects_admin_role(self):
        response = self.client.post(
            self.register_url,
            self._register_payload(email="admin@example.com", role=User.Role.ADMIN),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(User.objects.filter(email="admin@example.com").exists())

    def test_registration_rejects_duplicate_email_case_insensitive(self):
        User.objects.create_user(
            email="driver@example.com",
            password="StrongPassword123!",
            full_name="Existing User",
            phone="+213555000111",
            role=User.Role.DRIVER,
        )
        response = self.client.post(
            self.register_url,
            self._register_payload(email="Driver@Example.com"),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_registration_rejects_password_mismatch_and_weak_password(self):
        mismatch_resp = self.client.post(
            self.register_url,
            self._register_payload(password_confirm="DifferentPass123!"),
            format="json",
        )
        self.assertEqual(mismatch_resp.status_code, status.HTTP_400_BAD_REQUEST)

        weak_resp = self.client.post(
            self.register_url,
            self._register_payload(password="1234", password_confirm="1234"),
            format="json",
        )
        self.assertEqual(weak_resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_superuser_sets_admin_role(self):
        admin_user = User.objects.create_superuser(
            email="super@example.com",
            password="StrongPassword123!",
            full_name="Platform Admin",
        )
        self.assertEqual(admin_user.role, User.Role.ADMIN)
        self.assertTrue(admin_user.is_staff)
        self.assertTrue(admin_user.is_superuser)

    def test_login_returns_db_role_and_ignores_spoofed_role(self):
        User.objects.create_user(
            email="mechanic@example.com",
            password="StrongPassword123!",
            full_name="Ali Mechanic",
            phone="+213555000222",
            role=User.Role.MECHANIC,
        )
        response = self.client.post(
            self.login_url,
            {
                "email": "Mechanic@Example.com",
                "password": "StrongPassword123!",
                "role": User.Role.ADMIN,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["role"], User.Role.MECHANIC)

    def test_login_rejects_inactive_user_and_bad_password(self):
        User.objects.create_user(
            email="inactive@example.com",
            password="StrongPassword123!",
            full_name="Inactive User",
            is_active=False,
        )
        inactive_resp = self.client.post(
            self.login_url,
            {"email": "inactive@example.com", "password": "StrongPassword123!"},
            format="json",
        )
        self.assertEqual(inactive_resp.status_code, status.HTTP_401_UNAUTHORIZED)

        wrong_pass_resp = self.client.post(
            self.login_url,
            {"email": "inactive@example.com", "password": "WrongPassword!"},
            format="json",
        )
        self.assertEqual(wrong_pass_resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_token_refresh_rotates_and_blacklists_old_token(self):
        reg = self.client.post(
            self.register_url,
            self._register_payload(),
            format="json",
        )
        old_refresh = reg.data["refresh"]

        refresh_resp = self.client.post(
            self.refresh_url,
            {"refresh": old_refresh},
            format="json",
        )
        self.assertEqual(refresh_resp.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_resp.data)
        self.assertIn("refresh", refresh_resp.data)
        self.assertNotEqual(refresh_resp.data["refresh"], old_refresh)

        reuse_resp = self.client.post(
            self.refresh_url,
            {"refresh": old_refresh},
            format="json",
        )
        self.assertEqual(reuse_resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_blacklists_refresh_token_and_handles_invalid_tokens(self):
        reg = self.client.post(
            self.register_url,
            self._register_payload(),
            format="json",
        )
        access = reg.data["access"]
        refresh = reg.data["refresh"]

        unauth_logout = self.client.post(
            self.logout_url,
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(unauth_logout.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        logout_resp = self.client.post(
            self.logout_url,
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(logout_resp.status_code, status.HTTP_200_OK)

        refresh_after_logout = self.client.post(
            self.refresh_url,
            {"refresh": refresh},
            format="json",
        )
        self.assertEqual(refresh_after_logout.status_code, status.HTTP_401_UNAUTHORIZED)

        invalid_logout = self.client.post(
            self.logout_url,
            {"refresh": "not-a-valid-jwt"},
            format="json",
        )
        self.assertEqual(invalid_logout.status_code, status.HTTP_400_BAD_REQUEST)

    def test_me_get_and_patch_immutability(self):
        unauth_resp = self.client.get(self.me_url)
        self.assertEqual(unauth_resp.status_code, status.HTTP_401_UNAUTHORIZED)

        reg = self.client.post(
            self.register_url,
            self._register_payload(),
            format="json",
        )
        access = reg.data["access"]
        user_id = reg.data["user"]["id"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        get_resp = self.client.get(self.me_url)
        self.assertEqual(get_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(get_resp.data["email"], "driver@example.com")

        patch_resp = self.client.patch(
            self.me_url,
            {
                "full_name": "Karim Updated",
                "phone": "+213666999888",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
                "is_active": False,
                "email": "hacked@example.com",
            },
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(patch_resp.data["full_name"], "Karim Updated")
        self.assertEqual(patch_resp.data["phone"], "+213666999888")
        self.assertEqual(patch_resp.data["role"], User.Role.DRIVER)
        self.assertEqual(patch_resp.data["email"], "driver@example.com")
        self.assertTrue(patch_resp.data["is_active"])
        self.assertEqual(str(patch_resp.data["id"]), user_id)

        user = User.objects.get(id=user_id)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)


class PermissionTests(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.driver = User.objects.create_user(
            email="d@example.com",
            password="StrongPassword123!",
            full_name="Driver",
            role=User.Role.DRIVER,
        )
        self.depanneur = User.objects.create_user(
            email="dep@example.com",
            password="StrongPassword123!",
            full_name="Depanneur",
            role=User.Role.DEPANNEUR,
        )
        self.mechanic = User.objects.create_user(
            email="m@example.com",
            password="StrongPassword123!",
            full_name="Mechanic",
            role=User.Role.MECHANIC,
        )
        self.admin = User.objects.create_superuser(
            email="a@example.com",
            password="StrongPassword123!",
            full_name="Admin",
        )

    def _req(self, user):
        req = self.factory.get("/")
        req.user = user
        return req

    def test_role_permissions(self):
        self.assertTrue(IsDriver().has_permission(self._req(self.driver), None))
        self.assertFalse(IsDriver().has_permission(self._req(self.mechanic), None))

        self.assertTrue(IsDepanneur().has_permission(self._req(self.depanneur), None))
        self.assertFalse(IsDepanneur().has_permission(self._req(self.driver), None))

        self.assertTrue(IsMechanic().has_permission(self._req(self.mechanic), None))
        self.assertFalse(IsMechanic().has_permission(self._req(self.depanneur), None))

        self.assertTrue(IsAdmin().has_permission(self._req(self.admin), None))
        self.assertFalse(IsAdmin().has_permission(self._req(self.driver), None))

    def test_is_owner_or_admin_permission(self):
        perm = IsOwnerOrAdmin()
        owned_obj = SimpleNamespace(user=self.driver)

        self.assertTrue(
            perm.has_object_permission(self._req(self.driver), None, owned_obj)
        )
        self.assertTrue(
            perm.has_object_permission(self._req(self.driver), None, self.driver)
        )
        self.assertFalse(
            perm.has_object_permission(self._req(self.mechanic), None, owned_obj)
        )
        self.assertTrue(
            perm.has_object_permission(self._req(self.admin), None, owned_obj)
        )


@override_settings(ALLOWED_HOSTS=["localhost", "127.0.0.1", "testserver"])
class AutomaticProfileCreationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.register_url = "/api/v1/auth/register/"

    def _payload(self, email, role):
        return {
            "email": email,
            "password": "StrongPassword123!",
            "password_confirm": "StrongPassword123!",
            "full_name": f"{role.title()} User",
            "phone": "+213555000999",
            "role": role,
        }

    def test_registration_creates_driver_profile_automatically(self):
        resp = self.client.post(
            self.register_url,
            self._payload("auto_driver@example.com", User.Role.DRIVER),
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email="auto_driver@example.com")
        self.assertTrue(DriverProfile.objects.filter(user=user).exists())
        self.assertEqual(DriverProfile.objects.filter(user=user).count(), 1)
        self.assertFalse(DepanneurProfile.objects.filter(user=user).exists())
        self.assertFalse(MechanicProfile.objects.filter(user=user).exists())

    def test_registration_creates_depanneur_profile_pending_automatically(self):
        resp = self.client.post(
            self.register_url,
            self._payload("auto_dep@example.com", User.Role.DEPANNEUR),
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email="auto_dep@example.com")
        profile = DepanneurProfile.objects.get(user=user)
        self.assertEqual(profile.approval_status, ApprovalStatus.PENDING)

    def test_registration_creates_mechanic_profile_pending_automatically(self):
        resp = self.client.post(
            self.register_url,
            self._payload("auto_mech@example.com", User.Role.MECHANIC),
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email="auto_mech@example.com")
        profile = MechanicProfile.objects.get(user=user)
        self.assertEqual(profile.approval_status, ApprovalStatus.PENDING)

    def test_admin_user_does_not_receive_any_profile(self):
        admin_user = User.objects.create_superuser(
            email="auto_admin@example.com",
            password="StrongPassword123!",
            full_name="Auto Admin",
        )
        self.assertFalse(DriverProfile.objects.filter(user=admin_user).exists())
        self.assertFalse(DepanneurProfile.objects.filter(user=admin_user).exists())
        self.assertFalse(MechanicProfile.objects.filter(user=admin_user).exists())

    def test_failed_profile_creation_rolls_back_user_creation(self):
        with patch(
            "apps.accounts.serializers.DepanneurProfile.objects.get_or_create",
            side_effect=RuntimeError("Simulated DB failure"),
        ):
            with self.assertRaises(RuntimeError):
                self.client.post(
                    self.register_url,
                    self._payload("rollback_dep@example.com", User.Role.DEPANNEUR),
                    format="json",
                )

        self.assertFalse(User.objects.filter(email="rollback_dep@example.com").exists())

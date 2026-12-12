from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.common.choices import ApprovalStatus
from apps.depanneurs.models import DepanneurProfile
from apps.mechanics.models import MechanicProfile
from apps.tracking.models import TrackingEvent

from .choices import ProblemType, ProviderType, RequestMode, RequestStatus
from .models import ServiceRequest

User = get_user_model()


@override_settings(ALLOWED_HOSTS=["localhost", "127.0.0.1", "testserver"])
class ServiceRequestTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.driver = User.objects.create_user(
            email="driver1@example.com",
            password="StrongPassword123!",
            full_name="Driver One",
            phone="+213555100100",
            role=User.Role.DRIVER,
        )
        self.other_driver = User.objects.create_user(
            email="driver2@example.com",
            password="StrongPassword123!",
            full_name="Driver Two",
            role=User.Role.DRIVER,
        )
        self.dep_user = User.objects.create_user(
            email="dep1@example.com",
            password="StrongPassword123!",
            full_name="Depanneur One",
            role=User.Role.DEPANNEUR,
        )
        self.other_dep_user = User.objects.create_user(
            email="dep2@example.com",
            password="StrongPassword123!",
            full_name="Depanneur Two",
            role=User.Role.DEPANNEUR,
        )
        self.mech_user = User.objects.create_user(
            email="mech1@example.com",
            password="StrongPassword123!",
            full_name="Mechanic One",
            role=User.Role.MECHANIC,
        )
        self.other_mech_user = User.objects.create_user(
            email="mech2@example.com",
            password="StrongPassword123!",
            full_name="Mechanic Two",
            role=User.Role.MECHANIC,
        )

        self.dep_profile = DepanneurProfile.objects.create(
            user=self.dep_user,
            business_name="Algiers Tow",
            latitude=Decimal("36.753800"),
            longitude=Decimal("3.058800"),
            base_price=Decimal("1500.00"),
            price_per_km=Decimal("100.00"),
            approval_status=ApprovalStatus.APPROVED,
            is_available=True,
            is_online=True,
            allows_direct_request=True,
        )
        self.other_dep_profile = DepanneurProfile.objects.create(
            user=self.other_dep_user,
            business_name="Other Tow",
            approval_status=ApprovalStatus.APPROVED,
            is_available=True,
            is_online=True,
        )
        self.mech_profile = MechanicProfile.objects.create(
            user=self.mech_user,
            business_name="Pro Garage",
            base_price=Decimal("2200.00"),
            approval_status=ApprovalStatus.APPROVED,
            is_available=True,
            is_online=True,
            allows_direct_request=True,
        )
        self.other_mech_profile = MechanicProfile.objects.create(
            user=self.other_mech_user,
            business_name="Other Garage",
            approval_status=ApprovalStatus.APPROVED,
            is_available=True,
            is_online=True,
        )

    def _dep_payload(self, **overrides):
        data = {
            "provider_type": ProviderType.DEPANNEUR,
            "provider_id": str(self.dep_profile.id),
            "vehicle_label": "Renault Clio 4",
            "issue_description": "Flat tire on highway",
            "pickup_latitude": "36.763800",
            "pickup_longitude": "3.058800",
            "pickup_address": "Hydra, Algiers",
            "price_dzd": "1.00",  # should be ignored
            "status": RequestStatus.ACCEPTED,  # should be ignored
        }
        data.update(overrides)
        return data

    def _mech_payload(self, **overrides):
        data = {
            "provider_type": ProviderType.MECHANIC,
            "provider_id": str(self.mech_profile.id),
            "problem_type": ProblemType.ENGINE,
            "vehicle_label": "Peugeot 208",
            "issue_description": "Engine knocking",
            "pickup_latitude": "36.750000",
            "pickup_longitude": "3.050000",
            "pickup_address": "Bab El Oued, Algiers",
        }
        data.update(overrides)
        return data

    def test_anonymous_and_provider_cannot_create_driver_request(self):
        unauth = self.client.post("/api/v1/driver/requests/", self._dep_payload(), format="json")
        self.assertEqual(unauth.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_authenticate(user=self.dep_user)
        prov = self.client.post("/api/v1/driver/requests/", self._dep_payload(), format="json")
        self.assertEqual(prov.status_code, status.HTTP_403_FORBIDDEN)

    def test_depanneur_request_creation_reference_pricing_and_initial_tracking(self):
        self.client.force_authenticate(user=self.driver)
        resp = self.client.post("/api/v1/driver/requests/", self._dep_payload(), format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertTrue(resp.data["reference_code"].startswith("DG-"))
        self.assertEqual(resp.data["request_mode"], RequestMode.LIVE_DISPATCH)
        self.assertEqual(resp.data["status"], RequestStatus.PENDING)
        # Distance between 36.7538 and 36.7638 at same lon is ~1.11 km -> 1500 + 100*1.11 = 1611.00
        self.assertGreater(Decimal(resp.data["price_dzd"]), Decimal("1500.00"))
        self.assertNotEqual(Decimal(resp.data["price_dzd"]), Decimal("1.00"))

        req = ServiceRequest.objects.get(id=resp.data["id"])
        events = TrackingEvent.objects.filter(service_request=req)
        self.assertEqual(events.count(), 1)
        self.assertEqual(events.first().step_index, 0)
        self.assertEqual(events.first().step_label, RequestStatus.PENDING)

    def test_mechanic_request_creation_and_direct_request_restriction(self):
        self.client.force_authenticate(user=self.driver)
        resp = self.client.post("/api/v1/driver/requests/", self._mech_payload(), format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["request_mode"], RequestMode.MECHANIC_REQUEST)
        self.assertEqual(Decimal(resp.data["price_dzd"]), Decimal("2200.00"))

        self.mech_profile.allows_direct_request = False
        self.mech_profile.save()
        blocked = self.client.post("/api/v1/driver/requests/", self._mech_payload(), format="json")
        self.assertEqual(blocked.status_code, status.HTTP_400_BAD_REQUEST)

    def test_provider_approval_online_and_availability_validation(self):
        self.client.force_authenticate(user=self.driver)

        for bad_status in (
            ApprovalStatus.PENDING,
            ApprovalStatus.REJECTED,
            ApprovalStatus.SUSPENDED,
        ):
            self.dep_profile.approval_status = bad_status
            self.dep_profile.save()
            resp = self.client.post("/api/v1/driver/requests/", self._dep_payload(), format="json")
            self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

        self.dep_profile.approval_status = ApprovalStatus.APPROVED
        self.dep_profile.is_online = False
        self.dep_profile.save()
        offline_resp = self.client.post("/api/v1/driver/requests/", self._dep_payload(), format="json")
        self.assertEqual(offline_resp.status_code, status.HTTP_400_BAD_REQUEST)

        self.dep_profile.is_online = True
        self.dep_profile.is_available = False
        self.dep_profile.save()
        unavail_resp = self.client.post("/api/v1/driver/requests/", self._dep_payload(), format="json")
        self.assertEqual(unavail_resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_depanneur_workflow_transitions_and_completion_immutability(self):
        self.client.force_authenticate(user=self.driver)
        create_resp = self.client.post("/api/v1/driver/requests/", self._dep_payload(), format="json")
        req_id = create_resp.data["id"]

        # Driver cannot accept own request
        self.assertEqual(
            self.client.patch(
                f"/api/v1/depanneur/requests/{req_id}/status/",
                {"status": RequestStatus.ACCEPTED},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Other depanneur cannot accept
        self.client.force_authenticate(user=self.other_dep_user)
        self.assertEqual(
            self.client.patch(
                f"/api/v1/depanneur/requests/{req_id}/status/",
                {"status": RequestStatus.ACCEPTED},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Assigned depanneur cannot skip PENDING -> COMPLETED
        self.client.force_authenticate(user=self.dep_user)
        self.assertEqual(
            self.client.patch(
                f"/api/v1/depanneur/requests/{req_id}/status/",
                {"status": RequestStatus.COMPLETED},
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # PENDING -> ACCEPTED -> EN_ROUTE -> COMPLETED
        self.assertEqual(
            self.client.patch(
                f"/api/v1/depanneur/requests/{req_id}/status/",
                {"status": RequestStatus.ACCEPTED},
                format="json",
            ).status_code,
            status.HTTP_200_OK,
        )
        # Concurrent/duplicate acceptance fails
        self.assertEqual(
            self.client.patch(
                f"/api/v1/depanneur/requests/{req_id}/status/",
                {"status": RequestStatus.ACCEPTED},
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/v1/depanneur/requests/{req_id}/status/",
                {"status": RequestStatus.EN_ROUTE},
                format="json",
            ).status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/v1/depanneur/requests/{req_id}/status/",
                {"status": RequestStatus.COMPLETED},
                format="json",
            ).status_code,
            status.HTTP_200_OK,
        )

        # Completed request is immutable
        self.assertEqual(
            self.client.patch(
                f"/api/v1/depanneur/requests/{req_id}/status/",
                {"status": RequestStatus.REFUSED},
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(len(self.client.get("/api/v1/depanneur/history/").data), 1)

    def test_mechanic_workflow_and_diagnostic_note(self):
        self.client.force_authenticate(user=self.driver)
        create_resp = self.client.post("/api/v1/driver/requests/", self._mech_payload(), format="json")
        req_id = create_resp.data["id"]

        self.client.force_authenticate(user=self.mech_user)
        for next_status in (
            RequestStatus.ACCEPTED,
            RequestStatus.EN_ROUTE,
            RequestStatus.VEHICLE_PICKED_UP,
            RequestStatus.AT_GARAGE,
            RequestStatus.REPAIRING,
        ):
            resp = self.client.patch(
                f"/api/v1/mechanic/requests/{req_id}/status/",
                {"status": next_status},
                format="json",
            )
            self.assertEqual(resp.status_code, status.HTTP_200_OK)

        # Diagnostic note by assigned mechanic
        diag_resp = self.client.patch(
            f"/api/v1/mechanic/requests/{req_id}/diagnostic/",
            {"diagnostic_note": "Alternator belt replaced."},
            format="json",
        )
        self.assertEqual(diag_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(diag_resp.data["diagnostic_note"], "Alternator belt replaced.")

        # Other mechanic cannot update diagnostic
        self.client.force_authenticate(user=self.other_mech_user)
        self.assertEqual(
            self.client.patch(
                f"/api/v1/mechanic/requests/{req_id}/diagnostic/",
                {"diagnostic_note": "Tampered"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Complete
        self.client.force_authenticate(user=self.mech_user)
        self.assertEqual(
            self.client.patch(
                f"/api/v1/mechanic/requests/{req_id}/status/",
                {"status": RequestStatus.COMPLETED},
                format="json",
            ).status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(len(self.client.get("/api/v1/mechanic/history/").data), 1)

    def test_provider_refusal_and_driver_cancellation_and_ownership(self):
        self.client.force_authenticate(user=self.driver)
        r1 = self.client.post("/api/v1/driver/requests/", self._dep_payload(), format="json").data["id"]
        r2 = self.client.post("/api/v1/driver/requests/", self._dep_payload(), format="json").data["id"]

        # Other driver cannot view or cancel
        self.client.force_authenticate(user=self.other_driver)
        self.assertEqual(
            self.client.get(f"/api/v1/driver/requests/{r1}/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(f"/api/v1/driver/requests/{r1}/cancel/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Owner driver cancels r1
        self.client.force_authenticate(user=self.driver)
        cancel_resp = self.client.post(f"/api/v1/driver/requests/{r1}/cancel/")
        self.assertEqual(cancel_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(cancel_resp.data["status"], RequestStatus.CANCELLED)

        # Assigned depanneur refuses r2
        self.client.force_authenticate(user=self.dep_user)
        refuse_resp = self.client.patch(
            f"/api/v1/depanneur/requests/{r2}/status/",
            {"status": RequestStatus.REFUSED},
            format="json",
        )
        self.assertEqual(refuse_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(refuse_resp.data["status"], RequestStatus.REFUSED)

        self.client.force_authenticate(user=self.driver)
        self.assertEqual(len(self.client.get("/api/v1/driver/requests/history/").data), 2)

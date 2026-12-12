from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.common.choices import ApprovalStatus
from apps.depanneurs.models import DepanneurProfile
from apps.service_requests.choices import ProblemType, ProviderType, RequestStatus
from apps.service_requests.services import create_service_request, transition_request_status

from .models import GpsLocation

User = get_user_model()


@override_settings(ALLOWED_HOSTS=["localhost", "127.0.0.1", "testserver"])
class TrackingTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.driver = User.objects.create_user(
            email="drv@example.com",
            password="StrongPassword123!",
            full_name="Driver",
            role=User.Role.DRIVER,
        )
        self.dep_user = User.objects.create_user(
            email="dep@example.com",
            password="StrongPassword123!",
            full_name="Depanneur",
            role=User.Role.DEPANNEUR,
        )
        self.other_user = User.objects.create_user(
            email="other@example.com",
            password="StrongPassword123!",
            full_name="Other Dep",
            role=User.Role.DEPANNEUR,
        )
        self.dep_profile = DepanneurProfile.objects.create(
            user=self.dep_user,
            business_name="Track Tow",
            approval_status=ApprovalStatus.APPROVED,
            is_available=True,
            is_online=True,
            allows_direct_request=True,
        )
        self.service_request = create_service_request(
            driver=self.driver,
            provider_type=ProviderType.DEPANNEUR,
            provider_id=self.dep_profile.id,
            problem_type=ProblemType.TIRE,
            vehicle_label="Golf 7",
            issue_description="Puncture",
            pickup_latitude=Decimal("36.750000"),
            pickup_longitude=Decimal("3.050000"),
            pickup_address="Algiers",
        )

    def test_gps_location_authorization_and_coordinate_validation(self):
        url = f"/api/v1/tracking/{self.service_request.id}/location/"

        # Reject while PENDING
        self.client.force_authenticate(user=self.dep_user)
        self.assertEqual(
            self.client.post(
                url,
                {"latitude": "36.751000", "longitude": "3.051000"},
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Accept request
        transition_request_status(
            service_request_id=self.service_request.id,
            actor_user=self.dep_user,
            new_status=RequestStatus.ACCEPTED,
        )

        # Driver cannot submit provider GPS
        self.client.force_authenticate(user=self.driver)
        self.assertEqual(
            self.client.post(
                url,
                {"latitude": "36.751000", "longitude": "3.051000"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Unrelated user cannot submit or view tracking
        self.client.force_authenticate(user=self.other_user)
        self.assertEqual(
            self.client.post(
                url,
                {"latitude": "36.751000", "longitude": "3.051000"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.get(f"/api/v1/tracking/{self.service_request.id}/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Invalid coordinates rejected
        self.client.force_authenticate(user=self.dep_user)
        self.assertEqual(
            self.client.post(
                url,
                {"latitude": "95.000000", "longitude": "3.051000"},
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.post(
                url,
                {"latitude": "36.751000", "longitude": "190.000000"},
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Valid GPS updates
        self.assertEqual(
            self.client.post(
                url,
                {"latitude": "36.751000", "longitude": "3.051000"},
                format="json",
            ).status_code,
            status.HTTP_201_CREATED,
        )
        # Immediate identical coordinates do not create duplicate row
        self.assertEqual(
            self.client.post(
                url,
                {"latitude": "36.751000", "longitude": "3.051000"},
                format="json",
            ).status_code,
            status.HTTP_201_CREATED,
        )
        self.assertEqual(
            GpsLocation.objects.filter(service_request=self.service_request).count(), 1
        )

        # Different coordinates create a new row
        self.assertEqual(
            self.client.post(
                url,
                {"latitude": "36.752000", "longitude": "3.052000"},
                format="json",
            ).status_code,
            status.HTTP_201_CREATED,
        )
        self.assertEqual(
            GpsLocation.objects.filter(service_request=self.service_request).count(), 2
        )

    def test_tracking_timeline_and_completed_request_rejects_gps(self):
        transition_request_status(
            service_request_id=self.service_request.id,
            actor_user=self.dep_user,
            new_status=RequestStatus.ACCEPTED,
        )
        self.client.force_authenticate(user=self.dep_user)
        self.client.post(
            f"/api/v1/tracking/{self.service_request.id}/location/",
            {"latitude": "36.753000", "longitude": "3.053000"},
            format="json",
        )

        self.client.force_authenticate(user=self.driver)
        summary_resp = self.client.get(f"/api/v1/tracking/{self.service_request.id}/")
        self.assertEqual(summary_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(summary_resp.data["current_status"], RequestStatus.ACCEPTED)
        self.assertEqual(summary_resp.data["current_step"], 1)
        self.assertEqual(len(summary_resp.data["timeline"]), 2)
        self.assertEqual(
            summary_resp.data["latest_provider_location"]["latitude"], "36.753000"
        )

        history_resp = self.client.get(
            f"/api/v1/tracking/{self.service_request.id}/locations/"
        )
        self.assertEqual(history_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(history_resp.data), 1)

        # Complete request -> GPS updates rejected
        transition_request_status(
            service_request_id=self.service_request.id,
            actor_user=self.dep_user,
            new_status=RequestStatus.EN_ROUTE,
        )
        transition_request_status(
            service_request_id=self.service_request.id,
            actor_user=self.dep_user,
            new_status=RequestStatus.COMPLETED,
        )
        self.client.force_authenticate(user=self.dep_user)
        self.assertEqual(
            self.client.post(
                f"/api/v1/tracking/{self.service_request.id}/location/",
                {"latitude": "36.754000", "longitude": "3.054000"},
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.common.choices import ApprovalStatus
from apps.depanneurs.models import DepanneurProfile
from apps.mechanics.models import MechanicProfile
from apps.service_requests.choices import ProblemType, ProviderType, RequestStatus
from apps.service_requests.services import create_service_request, transition_request_status

from .models import Review

User = get_user_model()


@override_settings(ALLOWED_HOSTS=["localhost", "127.0.0.1", "testserver"])
class ReviewTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.driver = User.objects.create_user(
            email="drv_rev@example.com",
            password="StrongPassword123!",
            full_name="Driver Rev",
            role=User.Role.DRIVER,
        )
        self.other_driver = User.objects.create_user(
            email="other_drv_rev@example.com",
            password="StrongPassword123!",
            full_name="Other Driver",
            role=User.Role.DRIVER,
        )
        self.dep_user = User.objects.create_user(
            email="dep_rev@example.com",
            password="StrongPassword123!",
            full_name="Depanneur Rev",
            role=User.Role.DEPANNEUR,
        )
        self.mech_user = User.objects.create_user(
            email="mech_rev@example.com",
            password="StrongPassword123!",
            full_name="Mechanic Rev",
            role=User.Role.MECHANIC,
        )
        self.dep_profile = DepanneurProfile.objects.create(
            user=self.dep_user,
            business_name="Rev Tow",
            approval_status=ApprovalStatus.APPROVED,
            is_available=True,
            is_online=True,
            allows_direct_request=True,
        )
        self.mech_profile = MechanicProfile.objects.create(
            user=self.mech_user,
            business_name="Rev Garage",
            approval_status=ApprovalStatus.APPROVED,
            is_available=True,
            is_online=True,
            allows_direct_request=True,
        )

    def _create_completed_dep_request(self, driver=None):
        sr = create_service_request(
            driver=driver or self.driver,
            provider_type=ProviderType.DEPANNEUR,
            provider_id=self.dep_profile.id,
            problem_type=ProblemType.TIRE,
            vehicle_label="Clio",
            issue_description="Flat tire",
            pickup_latitude=Decimal("36.750000"),
            pickup_longitude=Decimal("3.050000"),
        )
        transition_request_status(
            service_request_id=sr.id,
            actor_user=self.dep_user,
            new_status=RequestStatus.ACCEPTED,
        )
        transition_request_status(
            service_request_id=sr.id,
            actor_user=self.dep_user,
            new_status=RequestStatus.EN_ROUTE,
        )
        transition_request_status(
            service_request_id=sr.id,
            actor_user=self.dep_user,
            new_status=RequestStatus.COMPLETED,
        )
        return sr

    def test_create_review_updates_provider_rating_and_prevents_duplicates(self):
        sr1 = self._create_completed_dep_request(driver=self.driver)
        sr2 = self._create_completed_dep_request(driver=self.other_driver)

        # Anonymous rejected
        self.assertEqual(
            self.client.post(
                "/api/v1/reviews/",
                {"service_request_id": str(sr1.id), "rating": 5},
                format="json",
            ).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        # Provider cannot create review
        self.client.force_authenticate(user=self.dep_user)
        self.assertEqual(
            self.client.post(
                "/api/v1/reviews/",
                {"service_request_id": str(sr1.id), "rating": 5},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Other driver cannot review sr1
        self.client.force_authenticate(user=self.other_driver)
        self.assertEqual(
            self.client.post(
                "/api/v1/reviews/",
                {"service_request_id": str(sr1.id), "rating": 5},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Invalid rating (0 or 6) rejected
        self.client.force_authenticate(user=self.driver)
        self.assertEqual(
            self.client.post(
                "/api/v1/reviews/",
                {"service_request_id": str(sr1.id), "rating": 0},
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertEqual(
            self.client.post(
                "/api/v1/reviews/",
                {"service_request_id": str(sr1.id), "rating": 6},
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        # Valid review 5/5
        r1 = self.client.post(
            "/api/v1/reviews/",
            {
                "service_request_id": str(sr1.id),
                "rating": 5,
                "comment": "Fast and professional!",
            },
            format="json",
        )
        self.assertEqual(r1.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r1.data["rating"], 5)

        # Duplicate review on same request rejected
        dup = self.client.post(
            "/api/v1/reviews/",
            {"service_request_id": str(sr1.id), "rating": 4},
            format="json",
        )
        self.assertEqual(dup.status_code, status.HTTP_400_BAD_REQUEST)

        # Second driver submits 4/5 -> average becomes 4.50, total_reviews 2
        self.client.force_authenticate(user=self.other_driver)
        r2 = self.client.post(
            "/api/v1/reviews/",
            {"service_request_id": str(sr2.id), "rating": 4},
            format="json",
        )
        self.assertEqual(r2.status_code, status.HTTP_201_CREATED)

        self.dep_profile.refresh_from_db()
        self.assertEqual(self.dep_profile.total_reviews, 2)
        self.assertEqual(self.dep_profile.rating_average, Decimal("4.50"))

        # Public provider reviews list
        self.client.force_authenticate(user=None)
        pub_resp = self.client.get(
            f"/api/v1/reviews/providers/{self.dep_profile.id}/"
        )
        self.assertEqual(pub_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(pub_resp.data["count"], 2)

        # Driver my-reviews endpoint
        self.client.force_authenticate(user=self.driver)
        me_resp = self.client.get("/api/v1/reviews/me/")
        self.assertEqual(me_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(me_resp.data["count"], 1)

    def test_cannot_review_non_completed_request_and_mechanic_review_works(self):
        pending_req = create_service_request(
            driver=self.driver,
            provider_type=ProviderType.MECHANIC,
            provider_id=self.mech_profile.id,
            problem_type=ProblemType.ENGINE,
            vehicle_label="208",
            issue_description="Check engine",
            pickup_latitude=Decimal("36.750000"),
            pickup_longitude=Decimal("3.050000"),
        )

        self.client.force_authenticate(user=self.driver)
        self.assertEqual(
            self.client.post(
                "/api/v1/reviews/",
                {"service_request_id": str(pending_req.id), "rating": 5},
                format="json",
            ).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        transition_request_status(
            service_request_id=pending_req.id,
            actor_user=self.mech_user,
            new_status=RequestStatus.ACCEPTED,
        )
        transition_request_status(
            service_request_id=pending_req.id,
            actor_user=self.mech_user,
            new_status=RequestStatus.COMPLETED,
        )

        ok_resp = self.client.post(
            "/api/v1/reviews/",
            {"service_request_id": str(pending_req.id), "rating": 3, "comment": "Good"},
            format="json",
        )
        self.assertEqual(ok_resp.status_code, status.HTTP_201_CREATED)
        self.mech_profile.refresh_from_db()
        self.assertEqual(self.mech_profile.total_reviews, 1)
        self.assertEqual(self.mech_profile.rating_average, Decimal("3.00"))
        self.assertEqual(Review.objects.filter(mechanic=self.mech_profile).count(), 1)

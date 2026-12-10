from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from backend.accounts.models import DonorProfile, UserProfile
from backend.donations.models import Donation
from .models import CollectionPlan


User = get_user_model()


class CollectionListAPITests(APITestCase):
    def test_authenticated_user_can_list_collection_plans(self):
        user = User.objects.create_user(
            username="donor@example.com",
            email="donor@example.com",
            password="TestPassword123!",
        )
        UserProfile.objects.create(user=user, role="donor")
        donor = DonorProfile.objects.create(
            user=user,
            business_name="Test Bakery",
            business_type="bakery",
        )
        donation = Donation.objects.create(
            donor=donor,
            food_category="Bread",
            confirmed_quantity=5,
            available_from=timezone.now(),
            collection_deadline=timezone.now() + timedelta(days=1),
            storage_requirement="ambient",
            pickup_address="Test address",
            status="allocated",
        )
        CollectionPlan.objects.create(
            donation=donation,
            pickup_address=donation.pickup_address,
            deadline=donation.collection_deadline,
        )

        self.client.force_authenticate(user)
        response = self.client.get("/api/collections/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["donation_id"], donation.id)

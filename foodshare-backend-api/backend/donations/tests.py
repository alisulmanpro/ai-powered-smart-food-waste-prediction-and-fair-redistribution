from datetime import timedelta
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase
from backend.accounts.models import UserProfile, DonorProfile
from .models import Donation

User = get_user_model()

class DonationAPITests(APITestCase):
    def setUp(self):
        user = User.objects.create_user(username="donor@example.com", email="donor@example.com", password="TestPassword123!")
        UserProfile.objects.create(user=user, role="donor")
        self.donor = DonorProfile.objects.create(user=user, business_name="Bakery", business_type="bakery")
        self.client.force_authenticate(user)
        self.donation = Donation.objects.create(donor=self.donor, food_category="Bread", confirmed_quantity=5, available_from=timezone.now(), collection_deadline=timezone.now() + timedelta(days=1), storage_requirement="ambient", pickup_address="A")

    def test_owner_can_cancel_offered_donation(self):
        response = self.client.post(f"/api/donations/{self.donation.pk}/cancel/")
        self.assertEqual(response.status_code, 200)
        self.donation.refresh_from_db()
        self.assertEqual(self.donation.status, "cancelled")

# Create your tests here.

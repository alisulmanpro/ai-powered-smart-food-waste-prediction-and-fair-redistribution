from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

from backend.accounts.models import UserProfile, DonorProfile
from backend.donations.models import Donation
from .models import HistoricalFoodRecord, FoodPrediction


User = get_user_model()


class PredictionAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="donor@example.com",
            email="donor@example.com",
            password="TestPassword123!",
        )
        UserProfile.objects.create(user=self.user, role="donor")
        self.donor = DonorProfile.objects.create(
            user=self.user,
            business_name="Test Bakery",
            business_type="bakery",
        )
        self.client.force_authenticate(user=self.user)

    def test_donor_can_create_historical_record(self):
        response = self.client.post(
            reverse("historical-food-record-list-create"),
            {
                "record_date": str(date.today() - timedelta(days=1)),
                "meal_period": "breakfast",
                "food_category": "Bread",
                "quantity_prepared": "20.00",
                "quantity_sold": "12.00",
                "quantity_leftover": "8.00",
                "special_event": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(HistoricalFoodRecord.objects.count(), 1)
        self.assertEqual(
            HistoricalFoodRecord.objects.get().donor,
            self.donor,
        )

    def test_historical_record_rejects_invalid_quantities(self):
        response = self.client.post(
            reverse("historical-food-record-list-create"),
            {
                "record_date": str(date.today()),
                "meal_period": "lunch",
                "food_category": "Rice",
                "quantity_prepared": "10.00",
                "quantity_sold": "8.00",
                "quantity_leftover": "5.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(HistoricalFoodRecord.objects.count(), 0)

    def test_historical_record_rejects_future_date(self):
        response = self.client.post(
            reverse("historical-food-record-list-create"),
            {
                "record_date": str(date.today() + timedelta(days=1)),
                "meal_period": "lunch",
                "food_category": "Rice",
                "quantity_prepared": "10.00",
                "quantity_sold": "6.00",
                "quantity_leftover": "4.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(HistoricalFoodRecord.objects.count(), 0)

    def test_prediction_returns_insufficient_data_without_history(self):
        response = self.client.post(
            reverse("prediction-list-estimate"),
            {
                "target_date": str(date.today() + timedelta(days=1)),
                "food_category": "Bread",
                "meal_period": "breakfast",
                "special_event": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], "insufficient_data")
        self.assertIsNone(response.data["predicted_quantity"])

    def test_prediction_uses_historical_average(self):
        HistoricalFoodRecord.objects.create(
            donor=self.donor,
            record_date=date.today() - timedelta(days=2),
            meal_period="breakfast",
            food_category="Bread",
            quantity_prepared=20,
            quantity_sold=12,
            quantity_leftover=8,
        )
        HistoricalFoodRecord.objects.create(
            donor=self.donor,
            record_date=date.today() - timedelta(days=1),
            meal_period="breakfast",
            food_category="Bread",
            quantity_prepared=30,
            quantity_sold=20,
            quantity_leftover=10,
        )

        response = self.client.post(
            reverse("prediction-list-estimate"),
            {
                "target_date": str(date.today() + timedelta(days=1)),
                "food_category": "Bread",
                "meal_period": "breakfast",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], "estimated")
        self.assertEqual(
            Decimal(response.data["predicted_quantity"]),
            Decimal("9.00"),
        )
        self.assertEqual(response.data["historical_sample_count"], 2)

    def test_special_event_prediction_uses_matching_history_only(self):
        HistoricalFoodRecord.objects.create(
            donor=self.donor,
            record_date=date.today() - timedelta(days=2),
            meal_period="dinner",
            food_category="Rice",
            quantity_prepared=20,
            quantity_sold=12,
            quantity_leftover=8,
            special_event=False,
        )
        HistoricalFoodRecord.objects.create(
            donor=self.donor,
            record_date=date.today() - timedelta(days=1),
            meal_period="dinner",
            food_category="Rice",
            quantity_prepared=30,
            quantity_sold=18,
            quantity_leftover=12,
            special_event=True,
        )

        response = self.client.post(
            reverse("prediction-list-estimate"),
            {
                "target_date": str(date.today() + timedelta(days=1)),
                "food_category": "Rice",
                "meal_period": "dinner",
                "special_event": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], "estimated")
        self.assertEqual(
            Decimal(response.data["predicted_quantity"]),
            Decimal("12.00"),
        )
        self.assertEqual(response.data["historical_sample_count"], 1)

    def test_confirming_prediction_does_not_create_donation(self):
        prediction = FoodPrediction.objects.create(
            donor=self.donor,
            target_date=date.today() + timedelta(days=1),
            meal_period="lunch",
            food_category="Rice",
            predicted_quantity=Decimal("5.00"),
            historical_sample_count=2,
            status="estimated",
        )

        donation_count_before = Donation.objects.count()

        response = self.client.post(
            reverse("prediction-confirm", kwargs={"pk": prediction.pk}),
            {"actual_confirmed_quantity": "4.50"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            FoodPrediction.objects.get(pk=prediction.pk).status,
            "confirmed",
        )
        self.assertEqual(Donation.objects.count(), donation_count_before)

    def test_zero_quantity_confirmation_is_rejected(self):
        prediction = FoodPrediction.objects.create(
            donor=self.donor,
            target_date=date.today() + timedelta(days=1),
            meal_period="lunch",
            food_category="Rice",
            predicted_quantity=Decimal("5.00"),
            historical_sample_count=2,
            status="estimated",
        )

        response = self.client.post(
            reverse("prediction-confirm", kwargs={"pk": prediction.pk}),
            {"actual_confirmed_quantity": "0.00"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        prediction.refresh_from_db()
        self.assertEqual(prediction.status, "estimated")
        self.assertIsNone(prediction.actual_confirmed_quantity)

    def test_prediction_cannot_be_confirmed_twice(self):
        prediction = FoodPrediction.objects.create(
            donor=self.donor,
            target_date=date.today() + timedelta(days=1),
            meal_period="lunch",
            food_category="Rice",
            predicted_quantity=Decimal("5.00"),
            historical_sample_count=2,
            status="estimated",
        )

        first_response = self.client.post(
            reverse("prediction-confirm", kwargs={"pk": prediction.pk}),
            {"actual_confirmed_quantity": "4.50"},
            format="json",
        )
        second_response = self.client.post(
            reverse("prediction-confirm", kwargs={"pk": prediction.pk}),
            {"actual_confirmed_quantity": "3.50"},
            format="json",
        )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 400)

        prediction.refresh_from_db()
        self.assertEqual(
            prediction.actual_confirmed_quantity,
            Decimal("4.50"),
        )

    def test_donor_cannot_access_another_donors_prediction(self):
        other_user = User.objects.create_user(
            username="other@example.com",
            email="other@example.com",
            password="TestPassword123!",
        )
        UserProfile.objects.create(user=other_user, role="donor")
        other_donor = DonorProfile.objects.create(
            user=other_user,
            business_name="Other Bakery",
            business_type="bakery",
        )
        prediction = FoodPrediction.objects.create(
            donor=other_donor,
            target_date=date.today() + timedelta(days=1),
            meal_period="other",
            food_category="Bread",
            status="insufficient_data",
        )

        response = self.client.post(
            reverse("prediction-confirm", kwargs={"pk": prediction.pk}),
            {"actual_confirmed_quantity": "2.00"},
            format="json",
        )

        self.assertEqual(response.status_code, 404)

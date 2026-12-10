from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class HistoricalFoodRecord(models.Model):
    MEAL_PERIOD_CHOICES = [
        ("breakfast", "Breakfast"),
        ("lunch", "Lunch"),
        ("dinner", "Dinner"),
        ("other", "Other"),
    ]

    donor = models.ForeignKey(
        "accounts.DonorProfile",
        on_delete=models.CASCADE,
        related_name="historical_food_records",
    )
    record_date = models.DateField()
    meal_period = models.CharField(
        max_length=20,
        choices=MEAL_PERIOD_CHOICES,
        default="other",
    )
    food_category = models.CharField(max_length=100)
    quantity_prepared = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    quantity_sold = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    quantity_leftover = models.DecimalField(
        max_digits=10, decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    special_event = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-record_date", "-created_at"]
        indexes = [
            models.Index(fields=["donor", "record_date"]),
            models.Index(fields=["food_category", "meal_period"]),
        ]

    def __str__(self):
        return f"{self.food_category} - {self.record_date}"


class FoodPrediction(models.Model):
    STATUS_CHOICES = [
        ("estimated", "Estimated"),
        ("insufficient_data", "Insufficient Data"),
        ("confirmed", "Confirmed"),
    ]

    donor = models.ForeignKey(
        "accounts.DonorProfile",
        on_delete=models.CASCADE,
        related_name="food_predictions",
    )
    target_date = models.DateField()
    meal_period = models.CharField(
        max_length=20,
        choices=HistoricalFoodRecord.MEAL_PERIOD_CHOICES,
        default="other",
    )
    food_category = models.CharField(max_length=100)
    special_event = models.BooleanField(default=False)

    predicted_quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    actual_confirmed_quantity = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )

    method = models.CharField(
        max_length=50,
        default="historical_average_baseline",
    )
    historical_sample_count = models.PositiveIntegerField(default=0)
    status = models.CharField(
        max_length=25,
        choices=STATUS_CHOICES,
        default="insufficient_data",
    )
    confirmed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["donor", "target_date"]),
            models.Index(fields=["food_category", "status"]),
        ]

    def __str__(self):
        return f"Prediction #{self.pk} - {self.food_category}"

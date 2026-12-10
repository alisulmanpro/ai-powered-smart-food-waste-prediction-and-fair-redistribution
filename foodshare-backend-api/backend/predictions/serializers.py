from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers

from .models import HistoricalFoodRecord, FoodPrediction


class HistoricalFoodRecordSerializer(serializers.ModelSerializer):
    donor = serializers.IntegerField(source="donor_id", read_only=True)
    donor_name = serializers.CharField(
        source="donor.business_name",
        read_only=True,
    )

    class Meta:
        model = HistoricalFoodRecord
        fields = [
            "id", "donor", "donor_name", "record_date",
            "meal_period", "food_category",
            "quantity_prepared", "quantity_sold",
            "quantity_leftover", "special_event",
            "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "donor", "donor_name", "created_at", "updated_at",
        ]

    def validate_food_category(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError(
                "Food category cannot be empty."
            )
        return value

    def validate(self, attrs):
        prepared = attrs["quantity_prepared"]
        sold = attrs["quantity_sold"]
        leftover = attrs["quantity_leftover"]

        if prepared <= Decimal("0"):
            raise serializers.ValidationError({
                "quantity_prepared": "Prepared quantity must be greater than zero."
            })

        if sold + leftover > prepared:
            raise serializers.ValidationError({
                "quantity_leftover":
                    "Sold and leftover quantities cannot exceed prepared quantity."
            })

        if attrs["record_date"] > timezone.localdate():
            raise serializers.ValidationError({
                "record_date": "Historical record date cannot be in the future."
            })

        return attrs


class PredictionEstimateSerializer(serializers.Serializer):
    target_date = serializers.DateField()
    food_category = serializers.CharField(max_length=100)
    meal_period = serializers.ChoiceField(
        choices=HistoricalFoodRecord.MEAL_PERIOD_CHOICES,
        default="other",
    )
    special_event = serializers.BooleanField(default=False)

    def validate_target_date(self, value):
        if value < timezone.localdate():
            raise serializers.ValidationError(
                "Prediction date cannot be in the past."
            )
        return value

    def validate_food_category(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError(
                "Food category cannot be empty."
            )
        return value


class FoodPredictionSerializer(serializers.ModelSerializer):
    donor_name = serializers.CharField(
        source="donor.business_name",
        read_only=True,
    )
    is_estimate = serializers.SerializerMethodField()

    class Meta:
        model = FoodPrediction
        fields = [
            "id", "donor", "donor_name", "target_date",
            "meal_period", "food_category", "special_event",
            "predicted_quantity", "actual_confirmed_quantity",
            "method", "historical_sample_count", "status",
            "is_estimate", "confirmed_at", "created_at",
        ]
        read_only_fields = fields

    def get_is_estimate(self, obj):
        return obj.status == "estimated"


class PredictionConfirmationSerializer(serializers.Serializer):
    actual_confirmed_quantity = serializers.DecimalField(
        max_digits=10,
        decimal_places=2,
        min_value=Decimal("0.01"),
    )

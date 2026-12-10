from django.contrib import admin

from .models import HistoricalFoodRecord, FoodPrediction


@admin.register(HistoricalFoodRecord)
class HistoricalFoodRecordAdmin(admin.ModelAdmin):
    list_display = (
        "id", "donor", "record_date", "meal_period",
        "food_category", "quantity_prepared",
        "quantity_sold", "quantity_leftover",
    )
    list_filter = ("meal_period", "food_category", "special_event")
    search_fields = ("donor__business_name", "food_category")
    date_hierarchy = "record_date"


@admin.register(FoodPrediction)
class FoodPredictionAdmin(admin.ModelAdmin):
    list_display = (
        "id", "donor", "target_date", "food_category",
        "predicted_quantity", "status", "historical_sample_count",
    )
    list_filter = ("status", "meal_period", "food_category")
    search_fields = ("donor__business_name", "food_category")
    date_hierarchy = "target_date"

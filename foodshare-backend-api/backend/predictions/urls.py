from django.urls import path

from .views import (
    HistoricalFoodRecordListCreateAPIView,
    FoodPredictionListEstimateAPIView,
    FoodPredictionConfirmationAPIView,
)

urlpatterns = [
    path(
        "history/",
        HistoricalFoodRecordListCreateAPIView.as_view(),
        name="historical-food-record-list-create",
    ),
    path(
        "",
        FoodPredictionListEstimateAPIView.as_view(),
        name="prediction-list-estimate",
    ),
    path(
        "<int:pk>/confirm/",
        FoodPredictionConfirmationAPIView.as_view(),
        name="prediction-confirm",
    ),
]

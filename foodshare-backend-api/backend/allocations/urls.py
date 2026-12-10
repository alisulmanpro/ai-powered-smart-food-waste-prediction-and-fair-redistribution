from django.urls import path
from .views import (
    AllocationListCreateAPIView,
    AllocationDetailAPIView,
    AllocationRecommendationAPIView,
    AllocationResponseAPIView,
    AllocationDecisionAPIView,
)

urlpatterns = [
    path("", AllocationListCreateAPIView.as_view(), name="allocation-list-create"),
    path("<int:pk>/", AllocationDetailAPIView.as_view(), name="allocation-detail"),
    path("recommendations/<int:donation_id>/", AllocationRecommendationAPIView.as_view(), name="allocation-recommendations"),
    path("<int:pk>/respond/", AllocationResponseAPIView.as_view(), name="allocation-respond"),
    path("<int:pk>/decision/", AllocationDecisionAPIView.as_view(), name="allocation-decision"),
]

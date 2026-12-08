from django.urls import path
from .views import (
    DonationListCreateAPIView,
    DonationDetailAPIView,
)

urlpatterns = [
    path("", DonationListCreateAPIView.as_view(), name="donation-list-create"),
    path("<int:pk>/", DonationDetailAPIView.as_view(), name="donation-detail"),
]

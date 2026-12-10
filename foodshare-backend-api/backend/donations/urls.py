from django.urls import path
from .views import (
    DonationListCreateAPIView,
    DonationDetailAPIView,
    DonationCancelAPIView,
    AvailableDonationListAPIView,
)

urlpatterns = [
    path("", DonationListCreateAPIView.as_view(), name="donation-list-create"),
    path("<int:pk>/", DonationDetailAPIView.as_view(), name="donation-detail"),
    path("available/", AvailableDonationListAPIView.as_view(), name="donation-available"),
    path("<int:pk>/cancel/", DonationCancelAPIView.as_view(), name="donation-cancel"),
]

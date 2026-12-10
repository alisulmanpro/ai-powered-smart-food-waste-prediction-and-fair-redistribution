from django.urls import path
from .views import (
    MyRecipientProfileAPIView,
    AdminRecipientListAPIView,
    VerifyRecipientAPIView,
    AvailableDonationListAPIView,
)

urlpatterns = [
    path("me/", MyRecipientProfileAPIView.as_view(), name="recipient-me"),
    path("", AdminRecipientListAPIView.as_view(), name="recipient-list"),
    path("<int:pk>/verify/", VerifyRecipientAPIView.as_view(), name="recipient-verify"),
    path("available-donations/", AvailableDonationListAPIView.as_view(), name="recipient-available-donations"),
]

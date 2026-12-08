from django.urls import path
from .views import (
    DonorRegistrationAPIView,
    RecipientRegistrationAPIView,
    EmailLoginAPIView,
    MyProfileAPIView,
)

urlpatterns = [
    path("register/donor/", DonorRegistrationAPIView.as_view()),
    path("register/recipient/", RecipientRegistrationAPIView.as_view()),
    path("login/", EmailLoginAPIView.as_view()),
    path("me/", MyProfileAPIView.as_view()),
]

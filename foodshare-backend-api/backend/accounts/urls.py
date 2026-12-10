from django.urls import path
from .views import (
    DonorRegistrationAPIView,
    RecipientRegistrationAPIView,
    EmailLoginAPIView,
    MyProfileAPIView,
    AdminUserListAPIView,
    AdminUserStatusAPIView,
    AdminUserManageAPIView,
)

urlpatterns = [
    path("register/donor/", DonorRegistrationAPIView.as_view()),
    path("register/recipient/", RecipientRegistrationAPIView.as_view()),
    path("login/", EmailLoginAPIView.as_view()),
    path("me/", MyProfileAPIView.as_view()),
    path("users/", AdminUserListAPIView.as_view(), name="admin-user-list"),
    path("users/<int:pk>/status/", AdminUserStatusAPIView.as_view(), name="admin-user-status"),
    path("users/<int:pk>/manage/", AdminUserManageAPIView.as_view(), name="admin-user-manage"),
]

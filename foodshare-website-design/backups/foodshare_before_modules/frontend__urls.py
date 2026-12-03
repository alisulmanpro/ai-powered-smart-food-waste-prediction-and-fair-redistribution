
from django.urls import path
from . import views

app_name = "frontend"

urlpatterns = [
    path("", views.home, name="home"),
    path("dashboard/", views.dashboard, name="dashboard"),

    path("verify-users/", views.verify_users, name="verify_users"),
    path("organizations/<int:pk>/", views.organization_detail, name="organization_detail"),
    path("organizations/<int:pk>/review/", views.review_organization, name="review_organization"),

    path("allocations/", views.allocations, name="allocations"),
    path("allocations/create/", views.allocation_create, name="allocation_create"),
    path("allocations/<int:pk>/", views.allocation_detail, name="allocation_detail"),
    path("allocations/<int:pk>/review/", views.review_allocation, name="review_allocation"),
    path("allocations/<int:pk>/override/", views.allocation_override, name="allocation_override"),
]

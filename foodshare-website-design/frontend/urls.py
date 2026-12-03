
from django.urls import path
from . import views

app_name = "frontend"

urlpatterns = [
    path("logout/", views.logout_view, name="logout"),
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
    path("collections/", views.collections, name="collections"),
    path("collections/<int:pk>/complete/", views.complete_collection, name="complete_collection"),
    path("data-models/", views.data_models, name="data_models"),
    path("data-models/details/", views.model_details, name="model_details"),
    path("upload-data/", views.upload_data, name="upload_data"),
    path("settings/", views.platform_settings, name="platform_settings"),
    path("audit-log/", views.audit_log, name="audit_log"),
]

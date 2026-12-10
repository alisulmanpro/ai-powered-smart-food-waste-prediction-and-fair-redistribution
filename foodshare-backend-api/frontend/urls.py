
from django.urls import path
from . import views

app_name = "frontend"

urlpatterns = [
    path("logout/", views.logout_view, name="logout"),
    path("", views.home, name="home"),
    path("super-admin/login/", views.super_admin_login, name="super_admin_login"),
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
    path("users/", views.users, name="users"),
    path("users/create/", views.user_create, name="user_create"),
    path("users/export/", views.users_export, name="users_export"),
    path("users/<int:pk>/", views.user_detail, name="user_detail"),
    path("users/<int:pk>/edit/", views.user_edit, name="user_edit"),
    path("users/<int:pk>/action/", views.user_action, name="user_action"),
    path("users/<int:pk>/sessions/<int:session_id>/revoke/", views.revoke_session, name="revoke_session"),
    path("account/setup/<uidb64>/<token>/", views.account_setup, name="account_setup"),
]

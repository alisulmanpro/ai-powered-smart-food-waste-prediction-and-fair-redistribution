from backend.views import api_root
from django.urls import include, path

urlpatterns = [
    path("", api_root, name="api-root"),
    path("auth/", include("backend.accounts.urls")),
    path("donations/", include("backend.donations.urls")),
    path("recipients/", include("backend.recipients.urls")),
    path("allocations/", include("backend.allocations.urls")),
    path("predictions/", include("backend.predictions.urls")),
    path("collections/", include("backend.collections.urls")),
    path("notifications/", include("backend.notifications.urls")),
    path("reports/", include("backend.reports.urls")),
]

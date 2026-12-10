from django.urls import path
from .views import DashboardReportAPIView, DashboardReportCSVAPIView, PlatformSettingsAPIView, AuditLogListAPIView, HistoricalImportListAPIView
urlpatterns = [
    path("dashboard/", DashboardReportAPIView.as_view(), name="report-dashboard"),
    path("dashboard.csv", DashboardReportCSVAPIView.as_view(), name="report-dashboard-csv"),
    path("settings/", PlatformSettingsAPIView.as_view(), name="platform-settings"),
    path("audit/", AuditLogListAPIView.as_view(), name="audit-log-list"),
    path("historical-imports/", HistoricalImportListAPIView.as_view(), name="historical-import-list"),
]

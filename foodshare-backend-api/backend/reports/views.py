import csv
from django.db.models import Sum, Count
from django.http import HttpResponse
from rest_framework import serializers
from rest_framework.generics import ListAPIView, RetrieveUpdateAPIView
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from backend.donations.models import Donation
from backend.collections.models import CollectionPlan
from backend.allocations.models import Allocation
from frontend.models import AuditLog, HistoricalImport, PlatformSettings


class PlatformSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlatformSettings
        fields = ["platform_name", "support_email", "timezone_name", "maintenance_mode", "updated_at"]
        read_only_fields = ["updated_at"]


class AuditLogSerializer(serializers.ModelSerializer):
    actor_email = serializers.EmailField(source="actor.email", read_only=True, allow_null=True)
    class Meta:
        model = AuditLog
        fields = ["id", "actor", "actor_email", "action", "description", "entity_type", "entity_id", "created_at"]
        read_only_fields = fields


class HistoricalImportSerializer(serializers.ModelSerializer):
    class Meta:
        model = HistoricalImport
        fields = ["id", "filename", "records_imported", "records_rejected", "uploaded_by", "created_at"]
        read_only_fields = fields
class DashboardReportAPIView(APIView):
    permission_classes = [IsAdminUser]
    def get(self, request):
        donations = Donation.objects.all()
        if request.query_params.get("from"):
            donations = donations.filter(created_at__date__gte=request.query_params["from"])
        if request.query_params.get("to"):
            donations = donations.filter(created_at__date__lte=request.query_params["to"])
        category = request.query_params.get("food_category")
        if category:
            donations = donations.filter(food_category__iexact=category)
        def total(statuses):
            return donations.filter(status__in=statuses).aggregate(value=Sum("confirmed_quantity"))["value"] or 0
        collection_total = CollectionPlan.objects.count()
        collected = CollectionPlan.objects.filter(status="collected").count()
        return Response({
            "total_food_offered": total(["offered", "allocated", "accepted", "collected", "missed", "expired"]),
            "total_food_allocated": total(["allocated", "accepted", "collected"]),
            "total_food_successfully_redistributed": total(["collected"]),
            "total_uncollected_food": total(["missed", "expired"]),
            "total_missed_collections": CollectionPlan.objects.filter(status="missed").count(),
            "successful_collections": collected,
            "failed_collections": CollectionPlan.objects.filter(status__in=["missed", "cancelled"]).count(),
            "on_time_collection_percentage": round(collected * 100 / collection_total, 2) if collection_total else None,
            "donor_activity": donations.values("donor__user").annotate(donations=Count("id")).count(),
            "recipient_activity": Allocation.objects.values("recipient").distinct().count(),
        })


class DashboardReportCSVAPIView(DashboardReportAPIView):
    def get(self, request):
        response = super().get(request)
        output = HttpResponse(content_type="text/csv")
        output["Content-Disposition"] = 'attachment; filename="foodshare-report.csv"'
        writer = csv.writer(output)
        writer.writerow(["metric", "value"])
        for key, value in response.data.items():
            writer.writerow([key, value])
        return output


class PlatformSettingsAPIView(RetrieveUpdateAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = PlatformSettingsSerializer

    def get_object(self):
        return PlatformSettings.load()

    def perform_update(self, serializer):
        serializer.save()
        AuditLog.objects.create(actor=self.request.user, action="settings_updated", description="Platform settings updated", entity_type="PlatformSettings", entity_id=1)


class AuditLogListAPIView(ListAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = AuditLogSerializer
    queryset = AuditLog.objects.select_related("actor").all()


class HistoricalImportListAPIView(ListAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = HistoricalImportSerializer
    queryset = HistoricalImport.objects.select_related("uploaded_by").all()

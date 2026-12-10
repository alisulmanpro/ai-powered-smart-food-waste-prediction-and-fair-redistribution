from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from backend.donations.models import Donation
from .models import CollectionPlan
from .serializers import CollectionPlanSerializer

class CollectionListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = CollectionPlanSerializer
    permission_classes = [IsAuthenticated]
    def get_queryset(self):
        qs = CollectionPlan.objects.select_related("donation", "assigned_to")
        if self.request.user.is_staff or self.request.user.is_superuser:
            return qs
        return qs.filter(donation__donor__user=self.request.user) | qs.filter(donation__allocated_to__user=self.request.user)
    def perform_create(self, serializer):
        if not (self.request.user.is_staff or self.request.user.is_superuser):
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only administrators can create collection plans.")
        donation = get_object_or_404(Donation, pk=self.request.data.get("donation_id"))
        if donation.status not in ("allocated", "accepted"):
            from rest_framework.exceptions import ValidationError
            raise ValidationError("Only allocated donations can be planned for collection.")
        serializer.save(donation=donation, pickup_address=donation.pickup_address, deadline=donation.collection_deadline)

class CollectionDetailAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = CollectionPlanSerializer
    permission_classes = [IsAuthenticated]
    def get_queryset(self):
        qs = CollectionPlan.objects.select_related("donation", "assigned_to")
        if self.request.user.is_staff or self.request.user.is_superuser:
            return qs
        return qs.filter(donation__donor__user=self.request.user) | qs.filter(donation__allocated_to__user=self.request.user)

    def perform_update(self, serializer):
        if not (self.request.user.is_staff or self.request.user.is_superuser):
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only administrators can modify collection plans.")
        serializer.save()

class CollectionStatusAPIView(APIView):
    permission_classes = [IsAdminUser]
    def post(self, request, pk):
        plan = get_object_or_404(CollectionPlan, pk=pk)
        new_status = request.data.get("status")
        if new_status not in {"in_progress", "collected", "missed", "cancelled"}:
            return Response({"detail": "Invalid collection status."}, status=400)
        if plan.status in {"collected", "missed", "cancelled"}:
            return Response({"detail": "Collection is already final."}, status=400)
        plan.status = new_status
        plan.outcome_notes = request.data.get("outcome_notes", plan.outcome_notes)
        plan.save(update_fields=["status", "outcome_notes", "updated_at"])
        if new_status in {"collected", "missed"}:
            plan.donation.status = new_status
            plan.donation.save(update_fields=["status", "updated_at"])
        return Response(CollectionPlanSerializer(plan).data)


class CollectionReorderAPIView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        plan = get_object_or_404(CollectionPlan, pk=pk)
        try:
            order = int(request.data["route_order"])
        except (KeyError, TypeError, ValueError):
            return Response({"route_order": "A positive integer is required."}, status=400)
        if order < 1:
            return Response({"route_order": "A positive integer is required."}, status=400)
        plan.route_order = order
        plan.save(update_fields=["route_order", "updated_at"])
        return Response(CollectionPlanSerializer(plan).data)

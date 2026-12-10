from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from datetime import timedelta

from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import RetrieveAPIView

from backend.donations.models import Donation
from backend.recipients.models import RecipientProfile

from .models import Allocation
from .serializers import AllocationSerializer, AllocationCreateSerializer, AllocationResponseSerializer, AllocationDecisionSerializer
from backend.notifications.services import notify


def allocation_queryset_for_user(user):
    queryset = Allocation.objects.select_related(
        "donation",
        "donation__donor",
        "recipient",
        "allocated_by",
    )

    if user.is_staff or user.is_superuser:
        return queryset

    if hasattr(user, "donor_profile"):
        return queryset.filter(donation__donor__user=user)

    if hasattr(user, "recipient_profile"):
        return queryset.filter(recipient__user=user)

    return queryset.none()


class AllocationListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        allocations = allocation_queryset_for_user(request.user)
        serializer = AllocationSerializer(allocations, many=True)
        return Response(serializer.data)

    def post(self, request):
        if not (request.user.is_staff or request.user.is_superuser):
            raise PermissionDenied("Only administrators can create allocations.")

        input_serializer = AllocationCreateSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data

        try:
            with transaction.atomic():
                donation = get_object_or_404(
                    Donation.objects.select_for_update(),
                    pk=data["donation_id"],
                )

                recipient = get_object_or_404(
                    RecipientProfile.objects.select_for_update(),
                    pk=data["recipient_id"],
                )

                if donation.status != "offered" or donation.allocated_to_id:
                    raise ValidationError({
                        "donation_id": "This donation is not available for allocation."
                    })

                if not recipient.is_verified:
                    raise ValidationError({
                        "recipient_id": "Only verified recipients can receive donations."
                    })

                categories = [str(item).casefold() for item in (recipient.accepted_categories or [])]
                if donation.food_category.casefold() not in categories:
                    raise ValidationError({"recipient_id": "Recipient does not accept this food category."})
                if recipient.storage_type != donation.storage_requirement:
                    raise ValidationError({"recipient_id": "Recipient storage is incompatible with this donation."})
                if recipient.capacity < donation.confirmed_quantity:
                    raise ValidationError({"recipient_id": "Recipient capacity is insufficient."})

                if donation.collection_deadline <= timezone.now():
                    raise ValidationError({
                        "donation_id": "This donation's collection deadline has passed."
                    })

                allocation = Allocation.objects.create(
                    donation=donation,
                    recipient=recipient,
                    allocated_by=request.user,
                    notes=data.get("notes", ""),
                    response_deadline=min(timezone.now() + timedelta(hours=24), donation.collection_deadline),
                    score_breakdown={},
                    override_reason=data.get("override_reason", ""),
                )

                donation.allocated_to = recipient
                donation.status = "allocated"
                donation.save(update_fields=["allocated_to", "status", "updated_at"])
                notify(recipient.user, "allocation_assigned", "New allocation assigned", "A donation has been allocated to your organisation.", {"allocation_id": allocation.id})

        except IntegrityError:
            raise ValidationError({
                "donation_id": "This donation has already been allocated."
            })

        return Response(
            AllocationSerializer(allocation).data,
            status=status.HTTP_201_CREATED,
        )


class AllocationRecommendationAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, donation_id):
        if not (request.user.is_staff or request.user.is_superuser):
            raise PermissionDenied("Only administrators can view recommendations.")
        donation = get_object_or_404(Donation, pk=donation_id)
        if donation.status != "offered" or donation.collection_deadline <= timezone.now():
            raise ValidationError("Donation is not available for allocation.")
        recipients = RecipientProfile.objects.filter(is_verified=True).order_by("-need_level", "-capacity")
        results = []
        for recipient in recipients:
            categories = [str(item).casefold() for item in (recipient.accepted_categories or [])]
            if donation.food_category.casefold() not in categories or recipient.storage_type != donation.storage_requirement or recipient.capacity < donation.confirmed_quantity:
                continue
            breakdown = {"need": recipient.need_level * 20, "capacity": min(recipient.capacity, 100) / 10, "urgency": 10}
            results.append({"recipient_id": recipient.id, "organisation_name": recipient.organisation_name, "score": round(sum(breakdown.values()), 3), "score_breakdown": breakdown, "reason": "Verified recipient accepts this category, supports storage, and has sufficient capacity."})
        results.sort(key=lambda item: item["score"], reverse=True)
        return Response({"donation_id": donation.id, "recommendations": results, "nearest_match": results[0] if results else None})


class AllocationResponseAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        allocation = get_object_or_404(Allocation.objects.select_for_update().select_related("recipient", "donation"), pk=pk)
        if allocation.recipient.user_id != request.user.id:
            raise PermissionDenied("Only the allocated recipient can respond.")
        if allocation.status != "pending":
            raise ValidationError("This allocation has already received a response.")
        if allocation.response_deadline and allocation.response_deadline < timezone.now():
            allocation.status = "expired"
            allocation.save(update_fields=["status"])
            raise ValidationError("The response deadline has passed.")
        serializer = AllocationResponseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        decision = serializer.validated_data["decision"]
        allocation.status = decision
        allocation.responded_at = timezone.now()
        allocation.rejection_reason = serializer.validated_data.get("reason", "")
        allocation.save(update_fields=["status", "responded_at", "rejection_reason"])
        if decision == "rejected":
            allocation.donation.status = "offered"
            allocation.donation.allocated_to = None
            allocation.donation.save(update_fields=["status", "allocated_to", "updated_at"])
        else:
            allocation.donation.status = "accepted"
            allocation.donation.save(update_fields=["status", "updated_at"])
        notify(allocation.allocated_by, f"allocation_{decision}", f"Allocation {decision}", f"The recipient has {decision} the allocation.", {"allocation_id": allocation.id})
        return Response(AllocationSerializer(allocation).data)


class AllocationDecisionAPIView(APIView):
    permission_classes = [IsAdminUser]

    @transaction.atomic
    def post(self, request, pk):
        allocation = get_object_or_404(Allocation.objects.select_for_update(), pk=pk)
        serializer = AllocationDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        decision = serializer.validated_data["decision"]
        if decision == "rejected":
            allocation.status = "rejected"
            allocation.rejection_reason = serializer.validated_data["reason"]
            allocation.responded_at = timezone.now()
            allocation.donation.status = "offered"
            allocation.donation.allocated_to = None
            allocation.donation.save(update_fields=["status", "allocated_to", "updated_at"])
        else:
            allocation.status = "pending"
        allocation.save(update_fields=["status", "rejection_reason", "responded_at"])
        return Response(AllocationSerializer(allocation).data)


class AllocationDetailAPIView(RetrieveAPIView):
    serializer_class = AllocationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return allocation_queryset_for_user(self.request.user)

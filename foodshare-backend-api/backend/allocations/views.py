from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import RetrieveAPIView

from backend.donations.models import Donation
from backend.recipients.models import RecipientProfile

from .models import Allocation
from .serializers import AllocationSerializer, AllocationCreateSerializer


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

                if donation.collection_deadline <= timezone.now():
                    raise ValidationError({
                        "donation_id": "This donation's collection deadline has passed."
                    })

                allocation = Allocation.objects.create(
                    donation=donation,
                    recipient=recipient,
                    allocated_by=request.user,
                    notes=data.get("notes", ""),
                )

                donation.allocated_to = recipient
                donation.status = "allocated"
                donation.save(update_fields=["allocated_to", "status", "updated_at"])

        except IntegrityError:
            raise ValidationError({
                "donation_id": "This donation has already been allocated."
            })

        return Response(
            AllocationSerializer(allocation).data,
            status=status.HTTP_201_CREATED,
        )


class AllocationDetailAPIView(RetrieveAPIView):
    serializer_class = AllocationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return allocation_queryset_for_user(self.request.user)

from rest_framework import generics
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated

from .models import Donation
from .serializers import DonationSerializer
from django.shortcuts import get_object_or_404
from django.db import transaction
from rest_framework.response import Response
from rest_framework.views import APIView


def get_user_role(user):
    if user.is_staff or user.is_superuser:
        return "admin"

    if not hasattr(user, "user_profile"):
        return None

    return user.user_profile.role


class DonationListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = DonationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        role = get_user_role(user)

        if role == "admin":
            return Donation.objects.select_related(
                "donor", "allocated_to"
            ).all()

        if role == "donor":
            return Donation.objects.select_related(
                "donor", "allocated_to"
            ).filter(donor__user=user)

        if role == "recipient":
            recipient = getattr(user, "recipient_profile", None)

            if recipient and recipient.is_verified:
                return Donation.objects.select_related(
                    "donor", "allocated_to"
                ).filter(status="offered")

            return Donation.objects.none()

        return Donation.objects.none()

    def perform_create(self, serializer):
        user = self.request.user

        if get_user_role(user) != "donor":
            raise PermissionDenied(
                "Only donor accounts can create donations."
            )

        donor = getattr(user, "donor_profile", None)

        if donor is None:
            raise PermissionDenied("Donor profile not found.")

        serializer.save(donor=donor)


class DonationDetailAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = DonationSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "head", "options"]

    def get_queryset(self):
        user = self.request.user
        role = get_user_role(user)

        if role == "admin":
            return Donation.objects.select_related(
                "donor", "allocated_to"
            ).all()

        if role == "donor":
            return Donation.objects.select_related(
                "donor", "allocated_to"
            ).filter(donor__user=user)

        if role == "recipient":
            recipient = getattr(user, "recipient_profile", None)

            if recipient and recipient.is_verified:
                return Donation.objects.select_related(
                    "donor", "allocated_to"
                ).filter(status="offered")

        return Donation.objects.none()

    def update(self, request, *args, **kwargs):
        if get_user_role(request.user) != "donor":
            raise PermissionDenied(
                "Only donors can update their donations."
            )

        return super().update(request, *args, **kwargs)

    def perform_update(self, serializer):
        if serializer.instance.status != "offered":
            raise PermissionDenied(
                "Only offered donations can be edited."
            )

        serializer.save()


class DonationCancelAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        donation = get_object_or_404(Donation.objects.select_for_update(), pk=pk)
        if get_user_role(request.user) != "donor" or donation.donor.user_id != request.user.id:
            raise PermissionDenied("Only the owning donor can cancel this donation.")
        if donation.status not in {"offered", "allocated"}:
            raise ValidationError("Only offered or allocated donations can be cancelled.")
        donation.status = "cancelled"
        donation.save(update_fields=["status", "updated_at"])
        return Response(DonationSerializer(donation).data)


class AvailableDonationListAPIView(generics.ListAPIView):
    serializer_class = DonationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        recipient = getattr(self.request.user, "recipient_profile", None)
        if not recipient or not recipient.is_verified:
            return Donation.objects.none()
        from django.utils import timezone
        now = timezone.now()
        queryset = Donation.objects.filter(status="offered", available_from__lte=now, collection_deadline__gt=now)
        category = self.request.query_params.get("food_category")
        if category:
            queryset = queryset.filter(food_category__iexact=category)
        queryset = queryset.filter(storage_requirement=recipient.storage_type, confirmed_quantity__lte=recipient.capacity)
        categories = [str(item).casefold() for item in (recipient.accepted_categories or [])]
        if categories:
            from django.db.models import Q
            condition = Q()
            for item in categories:
                condition |= Q(food_category__iexact=item)
            queryset = queryset.filter(condition)
        else:
            queryset = queryset.none()
        return queryset.select_related("donor", "allocated_to")

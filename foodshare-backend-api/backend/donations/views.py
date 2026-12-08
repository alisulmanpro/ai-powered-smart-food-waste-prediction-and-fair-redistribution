from rest_framework import generics
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated

from .models import Donation
from .serializers import DonationSerializer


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

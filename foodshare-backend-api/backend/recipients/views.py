from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import RecipientProfile
from backend.donations.models import Donation
from backend.donations.serializers import DonationSerializer
from .serializers import (
    RecipientProfileSerializer,
    AdminRecipientSerializer,
)


class MyRecipientProfileAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = RecipientProfileSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        return get_object_or_404(
            RecipientProfile.objects.select_related("user"),
            user=self.request.user,
        )


class AdminRecipientListAPIView(generics.ListAPIView):
    serializer_class = AdminRecipientSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        return RecipientProfile.objects.select_related("user").order_by(
            "-created_at"
        )


class VerifyRecipientAPIView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        recipient = get_object_or_404(
            RecipientProfile.objects.select_related("user"),
            pk=pk,
        )

        recipient.is_verified = request.data.get("is_verified", True)
        if not isinstance(recipient.is_verified, bool):
            return Response({"detail": "is_verified must be a boolean."}, status=400)
        recipient.save(update_fields=["is_verified"])

        return Response({
            "message": "Recipient verified successfully.",
            "recipient_id": recipient.id,
            "organisation_name": recipient.organisation_name,
            "is_verified": recipient.is_verified,
        }, status=status.HTTP_200_OK)


class AvailableDonationListAPIView(generics.ListAPIView):
    serializer_class = DonationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        recipient = getattr(self.request.user, "recipient_profile", None)
        if not recipient or not recipient.is_verified:
            return Donation.objects.none()
        from django.utils import timezone
        categories = [str(item).casefold() for item in (recipient.accepted_categories or [])]
        if not categories:
            return Donation.objects.none()
        from django.db.models import Q
        category_query = Q()
        for category in categories:
            category_query |= Q(food_category__iexact=category)
        now = timezone.now()
        return Donation.objects.filter(
            category_query,
            status="offered",
            available_from__lte=now,
            storage_requirement=recipient.storage_type,
            confirmed_quantity__lte=recipient.capacity,
            collection_deadline__gt=timezone.now(),
        ).select_related("donor", "allocated_to")

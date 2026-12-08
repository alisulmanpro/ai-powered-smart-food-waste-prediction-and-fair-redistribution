from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import RecipientProfile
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

        if recipient.is_verified:
            return Response({
                "message": "Recipient is already verified.",
                "recipient_id": recipient.id,
                "is_verified": True,
            })

        recipient.is_verified = True
        recipient.save(update_fields=["is_verified"])

        return Response({
            "message": "Recipient verified successfully.",
            "recipient_id": recipient.id,
            "organisation_name": recipient.organisation_name,
            "is_verified": True,
        }, status=status.HTTP_200_OK)

from django.db import transaction
from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from backend.accounts.models import DonorProfile
from .models import HistoricalFoodRecord, FoodPrediction
from .serializers import (
    HistoricalFoodRecordSerializer,
    PredictionEstimateSerializer,
    FoodPredictionSerializer,
    PredictionConfirmationSerializer,
)


def is_admin(user):
    return user.is_staff or user.is_superuser


def get_donor_profile(user):
    try:
        return user.donor_profile
    except DonorProfile.DoesNotExist:
        return None


class HistoricalFoodRecordListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = HistoricalFoodRecordSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if is_admin(user):
            return HistoricalFoodRecord.objects.select_related("donor")

        donor = get_donor_profile(user)
        if donor:
            return HistoricalFoodRecord.objects.filter(
                donor=donor
            ).select_related("donor")

        return HistoricalFoodRecord.objects.none()

    def perform_create(self, serializer):
        if is_admin(self.request.user):
            raise PermissionDenied(
                "Historical records must be submitted through donor accounts "
                "until the administrator import workflow is available."
            )

        donor = get_donor_profile(self.request.user)
        if donor is None:
            raise PermissionDenied(
                "Only donor accounts can create historical food records."
            )

        serializer.save(donor=donor)


class FoodPredictionListEstimateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if is_admin(request.user):
            predictions = FoodPrediction.objects.select_related("donor")
        else:
            donor = get_donor_profile(request.user)
            if donor is None:
                raise PermissionDenied(
                    "Only donors and administrators can view predictions."
                )
            predictions = FoodPrediction.objects.filter(
                donor=donor
            ).select_related("donor")

        return Response(
            FoodPredictionSerializer(predictions, many=True).data
        )

    def post(self, request):
        donor = get_donor_profile(request.user)
        if donor is None:
            raise PermissionDenied(
                "Only donor accounts can request food predictions."
            )

        input_serializer = PredictionEstimateSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data

        historical_records = HistoricalFoodRecord.objects.filter(
            donor=donor,
            food_category__iexact=data["food_category"],
            meal_period=data["meal_period"],
            special_event=data["special_event"],
            record_date__lt=data["target_date"],
        )

        summary = historical_records.aggregate(
            average_leftover=Avg("quantity_leftover"),
            sample_count=Count("id"),
        )

        predicted_quantity = summary["average_leftover"]
        sample_count = summary["sample_count"]

        prediction_data = {
            "donor": donor,
            "target_date": data["target_date"],
            "meal_period": data["meal_period"],
            "food_category": data["food_category"],
            "special_event": data["special_event"],
            "historical_sample_count": sample_count,
        }

        if sample_count == 0 or predicted_quantity is None:
            prediction = FoodPrediction.objects.create(
                **prediction_data,
                predicted_quantity=None,
                status="insufficient_data",
            )
        else:
            prediction = FoodPrediction.objects.create(
                **prediction_data,
                predicted_quantity=predicted_quantity,
                method="historical_average_baseline",
                status="estimated",
            )

        return Response(
            FoodPredictionSerializer(prediction).data,
            status=status.HTTP_201_CREATED,
        )


class FoodPredictionConfirmationAPIView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        donor = get_donor_profile(request.user)
        if donor is None:
            raise PermissionDenied(
                "Only donors can confirm their food predictions."
            )

        prediction = get_object_or_404(
            FoodPrediction.objects.select_for_update(),
            pk=pk,
            donor=donor,
        )

        if prediction.status == "insufficient_data":
            raise ValidationError(
                "This prediction has no estimate to confirm."
            )

        if prediction.status == "confirmed":
            raise ValidationError(
                "This prediction has already been confirmed."
            )

        serializer = PredictionConfirmationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        prediction.actual_confirmed_quantity = (
            serializer.validated_data["actual_confirmed_quantity"]
        )
        prediction.status = "confirmed"
        prediction.confirmed_at = timezone.now()
        prediction.save(update_fields=[
            "actual_confirmed_quantity",
            "status",
            "confirmed_at",
        ])

        return Response({
            "message": (
                "Prediction confirmed. No donation has been created. "
                "Create a separate donation when you are ready to offer food."
            ),
            "prediction": FoodPredictionSerializer(prediction).data,
        })

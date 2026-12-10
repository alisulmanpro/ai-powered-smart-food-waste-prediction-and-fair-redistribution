from rest_framework import serializers
from .models import Allocation


class AllocationSerializer(serializers.ModelSerializer):
    donation_id = serializers.IntegerField(source="donation.id", read_only=True)
    food_category = serializers.CharField(
        source="donation.food_category",
        read_only=True,
    )
    quantity = serializers.IntegerField(
        source="donation.confirmed_quantity",
        read_only=True,
    )
    donor_name = serializers.CharField(
        source="donation.donor.business_name",
        read_only=True,
    )
    recipient_id = serializers.IntegerField(source="recipient.id", read_only=True)
    recipient_name = serializers.CharField(
        source="recipient.organisation_name",
        read_only=True,
    )
    allocated_by_email = serializers.EmailField(
        source="allocated_by.email",
        read_only=True,
    )

    class Meta:
        model = Allocation
        fields = [
            "id",
            "donation_id",
            "food_category",
            "quantity",
            "donor_name",
            "recipient_id",
            "recipient_name",
            "allocated_by_email",
            "notes",
            "status",
            "response_deadline",
            "responded_at",
            "rejection_reason",
            "score",
            "score_breakdown",
            "override_reason",
            "created_at",
        ]


class AllocationCreateSerializer(serializers.Serializer):
    donation_id = serializers.IntegerField(min_value=1)
    recipient_id = serializers.IntegerField(min_value=1)
    notes = serializers.CharField(required=False, allow_blank=True)
    override_reason = serializers.CharField(required=False, allow_blank=True)

class AllocationResponseSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["accepted", "rejected"])
    reason = serializers.CharField(required=False, allow_blank=True)


class AllocationDecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["approved", "rejected"])
    reason = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        if attrs["decision"] == "rejected" and not attrs.get("reason", "").strip():
            raise serializers.ValidationError({"reason": "A reason is required when rejecting an allocation."})
        return attrs

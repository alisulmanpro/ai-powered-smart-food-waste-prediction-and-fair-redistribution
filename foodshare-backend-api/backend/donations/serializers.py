from rest_framework import serializers
from .models import Donation


class DonationSerializer(serializers.ModelSerializer):
    donor_name = serializers.CharField(
        source="donor.business_name",
        read_only=True
    )

    allocated_to_name = serializers.CharField(
        source="allocated_to.organisation_name",
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = Donation
        fields = [
            "id",
            "donor",
            "donor_name",
            "allocated_to",
            "allocated_to_name",
            "food_category",
            "confirmed_quantity",
            "available_from",
            "collection_deadline",
            "storage_requirement",
            "pickup_address",
            "notes",
            "status",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "donor",
            "donor_name",
            "allocated_to",
            "allocated_to_name",
            "status",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        available_from = attrs.get(
            "available_from",
            getattr(self.instance, "available_from", None)
        )
        deadline = attrs.get(
            "collection_deadline",
            getattr(self.instance, "collection_deadline", None)
        )

        if available_from and deadline and deadline <= available_from:
            raise serializers.ValidationError({
                "collection_deadline":
                    "Collection deadline must be after available time."
            })

        return attrs

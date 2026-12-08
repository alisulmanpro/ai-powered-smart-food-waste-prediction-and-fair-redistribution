from rest_framework import serializers
from .models import RecipientProfile


class RecipientProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = RecipientProfile
        fields = [
            "id",
            "email",
            "organisation_name",
            "capacity",
            "storage_type",
            "accepted_categories",
            "hours_open",
            "need_level",
            "is_verified",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "email",
            "is_verified",
            "created_at",
        ]


class AdminRecipientSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = RecipientProfile
        fields = [
            "id",
            "email",
            "organisation_name",
            "capacity",
            "storage_type",
            "accepted_categories",
            "hours_open",
            "need_level",
            "is_verified",
            "created_at",
        ]
        read_only_fields = fields

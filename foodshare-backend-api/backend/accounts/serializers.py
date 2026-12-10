from django.contrib.auth import get_user_model, password_validation
from django.db import transaction
from rest_framework import serializers

from .models import UserProfile, DonorProfile
from backend.recipients.models import RecipientProfile

User = get_user_model()


class BaseRegistrationSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=8)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=20)
    address = serializers.CharField(required=False, allow_blank=True)

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("Email already registered.")
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("Email already registered.")
        return value

    def validate_password(self, value):
        password_validation.validate_password(value)
        return value

    def create_user(self, data, role):
        return User.objects.create_user(
            username=data["email"],
            email=data["email"],
            password=data["password"],
        )


class DonorRegistrationSerializer(BaseRegistrationSerializer):
    business_name = serializers.CharField(max_length=200)
    business_type = serializers.ChoiceField(
        choices=DonorProfile.BUSINESS_TYPE_CHOICES
    )

    @transaction.atomic
    def create(self, data):
        user = self.create_user(data, "donor")
        UserProfile.objects.create(
            user=user,
            role="donor",
            phone=data.get("phone", ""),
            address=data.get("address", ""),
        )
        DonorProfile.objects.create(
            user=user,
            business_name=data["business_name"],
            business_type=data["business_type"],
        )
        return user


class RecipientRegistrationSerializer(BaseRegistrationSerializer):
    organisation_name = serializers.CharField(max_length=200)
    capacity = serializers.IntegerField(required=False, min_value=0, default=0)
    storage_type = serializers.ChoiceField(
        choices=RecipientProfile.STORAGE_CHOICES,
        required=False,
        default="ambient",
    )
    accepted_categories = serializers.ListField(
        child=serializers.CharField(max_length=100),
        required=False,
        default=list,
    )
    hours_open = serializers.CharField(
        required=False, allow_blank=True, max_length=200
    )
    need_level = serializers.IntegerField(
        required=False, min_value=1, max_value=5, default=3
    )

    @transaction.atomic
    def create(self, data):
        user = self.create_user(data, "recipient")
        UserProfile.objects.create(
            user=user,
            role="recipient",
            phone=data.get("phone", ""),
            address=data.get("address", ""),
        )
        RecipientProfile.objects.create(
            user=user,
            organisation_name=data["organisation_name"],
            capacity=data.get("capacity", 0),
            storage_type=data.get("storage_type", "ambient"),
            accepted_categories=data.get("accepted_categories", []),
            hours_open=data.get("hours_open", ""),
            need_level=data.get("need_level", 3),
            is_verified=False,
        )
        return user


class MyProfileUpdateSerializer(serializers.Serializer):
    phone = serializers.CharField(required=False, allow_blank=True, max_length=20)
    address = serializers.CharField(required=False, allow_blank=True)
    latitude = serializers.DecimalField(required=False, max_digits=10, decimal_places=7, allow_null=True)
    longitude = serializers.DecimalField(required=False, max_digits=10, decimal_places=7, allow_null=True)


class AdminUserSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    email_verified = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name", "is_active", "is_staff", "role", "status", "email_verified", "date_joined"]
        read_only_fields = ["id", "email", "is_staff", "role", "date_joined"]

    def get_role(self, obj):
        profile = getattr(obj, "user_profile", None)
        return profile.role if profile else None

    def get_status(self, obj):
        return getattr(getattr(obj, "user_control", None), "status", "active")

    def get_email_verified(self, obj):
        return getattr(getattr(obj, "user_control", None), "email_verified", False)


def user_profile_data(user):
    profile = user.user_profile
    result = {
        "id": user.id,
        "email": user.email,
        "role": profile.role,
        "phone": profile.phone,
        "address": profile.address,
    }

    if profile.role == "donor":
        donor = getattr(user, "donor_profile", None)
        if donor is None:
            return result
        result["donor"] = {
            "business_name": donor.business_name,
            "business_type": donor.business_type,
        }

    elif profile.role == "recipient":
        recipient = getattr(user, "recipient_profile", None)
        if recipient is None:
            return result
        result["recipient"] = {
            "organisation_name": recipient.organisation_name,
            "capacity": recipient.capacity,
            "storage_type": recipient.storage_type,
            "accepted_categories": recipient.accepted_categories,
            "hours_open": recipient.hours_open,
            "need_level": recipient.need_level,
            "is_verified": recipient.is_verified,
        }

    return result

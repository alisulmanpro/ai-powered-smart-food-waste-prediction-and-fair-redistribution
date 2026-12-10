from django.contrib.auth import authenticate, get_user_model
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import ListAPIView
from rest_framework.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import (
    DonorRegistrationSerializer,
    RecipientRegistrationSerializer,
    user_profile_data,
    MyProfileUpdateSerializer,
    AdminUserSerializer,
)
from .models import UserProfile, UserControl, LoginAttempt
from django.utils import timezone

User = get_user_model()


class DonorRegistrationAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = DonorRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)

        return Response({
            "message": "Donor account created successfully.",
            "user": user_profile_data(user),
            "tokens": {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            },
        }, status=status.HTTP_201_CREATED)


class RecipientRegistrationAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RecipientRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)

        return Response({
            "message": "Recipient account created. Verification is pending.",
            "user": user_profile_data(user),
            "tokens": {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            },
        }, status=status.HTTP_201_CREATED)


class EmailLoginAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        password = request.data.get("password", "")

        if not email or not password:
            return Response(
                {"detail": "Email and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        account = User.objects.filter(email__iexact=email).first()

        if account is None:
            LoginAttempt.objects.create(email=email, failure_reason="Unknown account", ip_address=request.META.get("REMOTE_ADDR"), user_agent=request.META.get("HTTP_USER_AGENT", ""))
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        user = authenticate(
            request,
            username=account.get_username(),
            password=password,
        )

        control = getattr(user, "user_control", None) if user else None
        if user is None or not user.is_active or (control and not control.is_login_allowed()):
            LoginAttempt.objects.create(user=user, email=email, failure_reason="Invalid credentials or account unavailable", ip_address=request.META.get("REMOTE_ADDR"), user_agent=request.META.get("HTTP_USER_AGENT", ""))
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not hasattr(user, "user_profile"):
            return Response(
                {"detail": "User profile is not configured."},
                status=status.HTTP_403_FORBIDDEN,
            )

        refresh = RefreshToken.for_user(user)
        LoginAttempt.objects.create(user=user, email=email, successful=True, ip_address=request.META.get("REMOTE_ADDR"), user_agent=request.META.get("HTTP_USER_AGENT", ""))

        return Response({
            "message": "Login successful.",
            "user": user_profile_data(user),
            "tokens": {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            },
        })


class MyProfileAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not hasattr(request.user, "user_profile"):
            return Response(
                {"detail": "Profile not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(user_profile_data(request.user))

    def patch(self, request):
        profile = getattr(request.user, "user_profile", None)
        if profile is None:
            return Response({"detail": "Profile not found."}, status=404)
        serializer = MyProfileUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        for field, value in serializer.validated_data.items():
            setattr(profile, field, value)
        profile.save(update_fields=list(serializer.validated_data))
        return Response(user_profile_data(request.user))


class AdminUserListAPIView(ListAPIView):
    permission_classes = [IsAdminUser]
    serializer_class = AdminUserSerializer

    def get_queryset(self):
        return User.objects.select_related("user_profile").order_by("-date_joined")


class AdminUserStatusAPIView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        account = get_object_or_404(User, pk=pk)
        if account == request.user or account.is_superuser:
            raise PermissionDenied("This administrator account cannot be deactivated.")
        if "is_active" not in request.data or not isinstance(request.data["is_active"], bool):
            raise ValidationError({"is_active": "A boolean is required."})
        account.is_active = request.data["is_active"]
        account.save(update_fields=["is_active"])
        return Response(AdminUserSerializer(account).data)


class AdminUserManageAPIView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        account = get_object_or_404(User, pk=pk)
        if account == request.user or account.is_superuser:
            raise PermissionDenied("This administrator account cannot be changed.")
        profile = get_object_or_404(UserProfile, user=account)
        control, _ = UserControl.objects.get_or_create(user=account)
        if "role" in request.data:
            if request.data["role"] not in dict(UserProfile.ROLE_CHOICES):
                raise ValidationError({"role": "Invalid role."})
            profile.role = request.data["role"]; profile.save(update_fields=["role"])
            account.is_staff = profile.role == "admin"; account.save(update_fields=["is_staff"])
        for field in ("phone", "address"):
            if field in request.data:
                setattr(profile, field, request.data[field])
        profile.save(update_fields=["phone", "address"])
        if "status" in request.data:
            if request.data["status"] not in dict(UserControl.STATUS_CHOICES):
                raise ValidationError({"status": "Invalid status."})
            control.status = request.data["status"]
            control.moderation_reason = str(request.data.get("reason", ""))[:1000]
            control.save(update_fields=["status", "moderation_reason", "updated_at"])
        if "email_verified" in request.data:
            control.email_verified = bool(request.data["email_verified"]); control.save(update_fields=["email_verified", "updated_at"])
        return Response(AdminUserSerializer(account).data)

    def delete(self, request, pk):
        account = get_object_or_404(User, pk=pk)
        if account == request.user or account.is_superuser:
            raise PermissionDenied("This administrator account cannot be deleted.")
        account.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

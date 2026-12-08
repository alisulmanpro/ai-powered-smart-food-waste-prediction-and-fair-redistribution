from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class RecipientProfile(models.Model):
    STORAGE_CHOICES = [
        ("ambient", "Ambient"),
        ("fridge", "Fridge"),
        ("freezer", "Freezer"),
    ]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="recipient_profile")
    organisation_name = models.CharField(max_length=200)
    capacity = models.PositiveIntegerField(default=0)
    storage_type = models.CharField(max_length=20, choices=STORAGE_CHOICES, default="ambient")
    accepted_categories = models.JSONField(default=list, blank=True)
    hours_open = models.CharField(max_length=200, blank=True)
    need_level = models.PositiveSmallIntegerField(default=3, validators=[MinValueValidator(1), MaxValueValidator(5)])
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.organisation_name

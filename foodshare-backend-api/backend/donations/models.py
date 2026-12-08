from django.db import models
from django.core.validators import MinValueValidator


class Donation(models.Model):
    STATUS_CHOICES = [
        ("offered", "Offered"),
        ("allocated", "Allocated"),
        ("accepted", "Accepted"),
        ("collected", "Collected"),
        ("missed", "Missed"),
        ("expired", "Expired"),
        ("cancelled", "Cancelled"),
    ]

    STORAGE_CHOICES = [
        ("ambient", "Ambient"),
        ("fridge", "Fridge"),
        ("freezer", "Freezer"),
    ]

    donor = models.ForeignKey("accounts.DonorProfile", on_delete=models.CASCADE, related_name="donations")
    allocated_to = models.ForeignKey(
        "recipients.RecipientProfile",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="allocated_donations"
    )
    food_category = models.CharField(max_length=100)
    confirmed_quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    available_from = models.DateTimeField()
    collection_deadline = models.DateTimeField()
    storage_requirement = models.CharField(max_length=20, choices=STORAGE_CHOICES, default="ambient")
    pickup_address = models.TextField()
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="offered")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "created_at"])]

    def __str__(self):
        return f"{self.food_category} - {self.confirmed_quantity}"

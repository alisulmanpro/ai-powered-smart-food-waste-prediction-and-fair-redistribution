from django.db import models


class Organization(models.Model):
    ORGANIZATION_TYPES = [
        ("donor", "Food Donor"),
        ("ngo", "NGO / Charity"),
        ("receiver", "Food Receiver"),
        ("volunteer", "Volunteer Group"),
    ]

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("verified", "Verified"),
        ("rejected", "Rejected"),
    ]

    name = models.CharField(max_length=150)
    contact_person = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=25)
    organization_type = models.CharField(max_length=20, choices=ORGANIZATION_TYPES)
    location = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default="pending")
    submitted_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-submitted_at"]
        verbose_name_plural = "Organizations"

    def __str__(self):
        return self.name


class Allocation(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending Review"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("completed", "Completed"),
    ]

    donor = models.ForeignKey(
        Organization,
        on_delete=models.PROTECT,
        related_name="donations",
    )
    receiver = models.ForeignKey(
        Organization,
        on_delete=models.PROTECT,
        related_name="received_allocations",
    )

    food_item = models.CharField(max_length=150)
    quantity_kg = models.DecimalField(max_digits=10, decimal_places=2)
    pickup_location = models.CharField(max_length=200)
    scheduled_collection = models.DateTimeField()
    notes = models.TextField(blank=True)

    status = models.CharField(
        max_length=15,
        choices=STATUS_CHOICES,
        default="pending",
    )

    is_overridden = models.BooleanField(default=False)
    override_reason = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.food_item} — {self.donor.name} to {self.receiver.name}"

class AuditLog(models.Model):
    actor = models.ForeignKey(
        "auth.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    action = models.CharField(max_length=100)
    description = models.TextField()
    entity_type = models.CharField(max_length=80, blank=True)
    entity_id = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} — {self.created_at}"


class PlatformSettings(models.Model):
    platform_name = models.CharField(max_length=120, default="FoodShare")
    support_email = models.EmailField(default="support@foodshare.org")
    timezone_name = models.CharField(max_length=80, default="Asia/Karachi")
    maintenance_mode = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return self.platform_name


class HistoricalImport(models.Model):
    filename = models.CharField(max_length=255)
    records_imported = models.PositiveIntegerField(default=0)
    records_rejected = models.PositiveIntegerField(default=0)
    uploaded_by = models.ForeignKey(
        "auth.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.filename

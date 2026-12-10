from django.conf import settings
from django.db import models

class CollectionPlan(models.Model):
    STATUS_CHOICES = [("planned", "Planned"), ("in_progress", "In progress"), ("collected", "Collected"), ("missed", "Missed"), ("cancelled", "Cancelled")]
    donation = models.OneToOneField("donations.Donation", on_delete=models.PROTECT, related_name="collection_plan")
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="collection_plans")
    pickup_address = models.TextField()
    deadline = models.DateTimeField()
    route_order = models.PositiveIntegerField(default=1)
    distance_km = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    travel_minutes = models.PositiveIntegerField(null=True, blank=True)
    route_status = models.CharField(max_length=20, default="unavailable")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="planned")
    outcome_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["route_order", "deadline"]

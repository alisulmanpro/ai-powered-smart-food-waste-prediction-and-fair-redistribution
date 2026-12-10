from django.conf import settings
from django.db import models


class Allocation(models.Model):
    STATUS_CHOICES = [("pending", "Pending recipient response"), ("accepted", "Accepted"), ("rejected", "Rejected"), ("expired", "Response expired")]
    donation = models.OneToOneField(
        "donations.Donation",
        on_delete=models.PROTECT,
        related_name="allocation",
    )
    recipient = models.ForeignKey(
        "recipients.RecipientProfile",
        on_delete=models.PROTECT,
        related_name="allocations",
    )
    allocated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_allocations",
    )
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    response_deadline = models.DateTimeField(null=True, blank=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    score = models.DecimalField(max_digits=7, decimal_places=3, null=True, blank=True)
    score_breakdown = models.JSONField(default=dict, blank=True)
    override_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Allocation #{self.pk} - Donation #{self.donation_id}"

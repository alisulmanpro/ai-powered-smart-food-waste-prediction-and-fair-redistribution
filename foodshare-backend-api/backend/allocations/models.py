from django.conf import settings
from django.db import models


class Allocation(models.Model):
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
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Allocation #{self.pk} - Donation #{self.donation_id}"

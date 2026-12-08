from django.contrib import admin
from .models import Donation


@admin.register(Donation)
class DonationAdmin(admin.ModelAdmin):
    list_display = ("food_category", "donor", "confirmed_quantity", "status", "created_at")
    list_filter = ("status", "storage_requirement")
    search_fields = ("food_category", "donor__business_name")

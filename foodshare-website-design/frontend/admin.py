from django.contrib import admin
from .models import Organization, Allocation


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "organization_type",
        "contact_person",
        "email",
        "status",
        "submitted_at",
    )
    list_filter = ("status", "organization_type")
    search_fields = ("name", "email", "contact_person")
    readonly_fields = ("submitted_at", "reviewed_at")


@admin.register(Allocation)
class AllocationAdmin(admin.ModelAdmin):
    list_display = (
        "food_item",
        "donor",
        "receiver",
        "quantity_kg",
        "status",
        "is_overridden",
        "created_at",
    )
    list_filter = ("status", "is_overridden")
    search_fields = ("food_item", "donor__name", "receiver__name")
    readonly_fields = ("created_at", "reviewed_at")
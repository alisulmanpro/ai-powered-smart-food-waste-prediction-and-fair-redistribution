from django.contrib import admin
from .models import Allocation


@admin.register(Allocation)
class AllocationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "donation",
        "recipient",
        "allocated_by",
        "created_at",
    )
    list_select_related = (
        "donation",
        "recipient",
        "allocated_by",
    )
    search_fields = (
        "donation__food_category",
        "recipient__organisation_name",
        "allocated_by__email",
    )
    readonly_fields = ("created_at",)

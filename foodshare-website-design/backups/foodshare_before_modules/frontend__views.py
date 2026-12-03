
from django.db import models
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Organization, Allocation
from .forms import AllocationForm, AllocationOverrideForm


def home(request):
    return render(request, "frontend/home.html")


def dashboard(request):
    stats = [
        {
            "label": "Total food rescued",
            "value": "12,840 kg",
            "change": "+12.8%",
            "icon": "leaf",
            "tone": "green",
        },
        {
            "label": "Active donations",
            "value": Allocation.objects.filter(
                status__in=["pending", "approved"]
            ).count(),
            "change": "Live allocations",
            "icon": "package",
            "tone": "orange",
        },
        {
            "label": "Verified organizations",
            "value": Organization.objects.filter(status="verified").count(),
            "change": "Verified",
            "icon": "users",
            "tone": "blue",
        },
        {
            "label": "Pending approvals",
            "value": Allocation.objects.filter(status="pending").count()
            + Organization.objects.filter(status="pending").count(),
            "change": "Needs attention",
            "icon": "clock",
            "tone": "purple",
        },
    ]
    return render(
        request,
        "frontend/dashboard.html",
        {
            "stats": stats,
            "pending_count": Organization.objects.filter(status="pending").count(),
        },
    )


# ORGANIZATION VERIFICATION

def verify_users(request):
    organizations = Organization.objects.all()
    status_filter = request.GET.get("status", "pending")
    search_query = request.GET.get("q", "").strip()

    if status_filter in ["pending", "verified", "rejected"]:
        organizations = organizations.filter(status=status_filter)
    elif status_filter != "all":
        status_filter = "pending"
        organizations = organizations.filter(status="pending")

    if search_query:
        organizations = organizations.filter(
            models.Q(name__icontains=search_query)
            | models.Q(email__icontains=search_query)
            | models.Q(contact_person__icontains=search_query)
        )

    context = {
        "organizations": organizations,
        "status_filter": status_filter,
        "search_query": search_query,
        "pending_count": Organization.objects.filter(status="pending").count(),
        "verified_count": Organization.objects.filter(status="verified").count(),
        "rejected_count": Organization.objects.filter(status="rejected").count(),
    }
    return render(request, "frontend/verify_users.html", context)


def organization_detail(request, pk):
    organization = get_object_or_404(Organization, pk=pk)
    return render(
        request,
        "frontend/organization_detail.html",
        {"organization": organization},
    )


@require_POST
def review_organization(request, pk):
    organization = get_object_or_404(Organization, pk=pk)
    action = request.POST.get("action")

    if action == "approve":
        organization.status = "verified"
        organization.reviewed_at = timezone.now()
        organization.save(update_fields=["status", "reviewed_at"])
        messages.success(request, f"{organization.name} has been verified.")

    elif action == "reject":
        organization.status = "rejected"
        organization.reviewed_at = timezone.now()
        organization.save(update_fields=["status", "reviewed_at"])
        messages.warning(request, f"{organization.name} has been rejected.")

    else:
        messages.error(request, "Invalid review action.")

    return redirect("frontend:verify_users")


# FOOD ALLOCATIONS

def allocations(request):
    records = Allocation.objects.select_related("donor", "receiver").all()
    status_filter = request.GET.get("status", "all")
    search_query = request.GET.get("q", "").strip()

    if status_filter in ["pending", "approved", "rejected", "completed"]:
        records = records.filter(status=status_filter)

    if search_query:
        records = records.filter(
            models.Q(food_item__icontains=search_query)
            | models.Q(donor__name__icontains=search_query)
            | models.Q(receiver__name__icontains=search_query)
        )

    context = {
        "allocations": records,
        "status_filter": status_filter,
        "search_query": search_query,
        "pending_users_count": Organization.objects.filter(status="pending").count(),
        "pending_count": Allocation.objects.filter(status="pending").count(),
        "approved_count": Allocation.objects.filter(status="approved").count(),
        "completed_count": Allocation.objects.filter(status="completed").count(),
    }
    return render(request, "frontend/allocations.html", context)


def allocation_create(request):
    if request.method == "POST":
        form = AllocationForm(request.POST)
        if form.is_valid():
            allocation = form.save()
            messages.success(request, "New food allocation has been created.")
            return redirect("frontend:allocation_detail", pk=allocation.pk)
    else:
        form = AllocationForm()

    return render(
        request,
        "frontend/allocation_form.html",
        {"form": form, "page_heading": "Create new allocation"},
    )


def allocation_detail(request, pk):
    allocation = get_object_or_404(
        Allocation.objects.select_related("donor", "receiver"),
        pk=pk,
    )
    return render(
        request,
        "frontend/allocation_detail.html",
        {"allocation": allocation},
    )


@require_POST
def review_allocation(request, pk):
    allocation = get_object_or_404(Allocation, pk=pk)
    action = request.POST.get("action")

    if allocation.status != "pending":
        messages.error(request, "Only pending allocations can be reviewed.")
        return redirect("frontend:allocation_detail", pk=pk)

    if action == "approve":
        allocation.status = "approved"
        allocation.reviewed_at = timezone.now()
        allocation.save(update_fields=["status", "reviewed_at"])
        messages.success(request, "Allocation approved successfully.")

    elif action == "reject":
        allocation.status = "rejected"
        allocation.reviewed_at = timezone.now()
        allocation.save(update_fields=["status", "reviewed_at"])
        messages.warning(request, "Allocation rejected.")

    else:
        messages.error(request, "Invalid review action.")

    return redirect("frontend:allocation_detail", pk=pk)


def allocation_override(request, pk):
    allocation = get_object_or_404(Allocation, pk=pk)

    if request.method == "POST":
        form = AllocationOverrideForm(request.POST, instance=allocation)
        if form.is_valid():
            updated_allocation = form.save(commit=False)
            updated_allocation.is_overridden = True
            updated_allocation.status = "pending"
            updated_allocation.reviewed_at = None
            updated_allocation.save()
            messages.success(
                request,
                "Allocation updated. It has been sent for review again.",
            )
            return redirect(
                "frontend:allocation_detail",
                pk=updated_allocation.pk,
            )
    else:
        form = AllocationOverrideForm(instance=allocation)

    return render(
        request,
        "frontend/allocation_override.html",
        {"form": form, "allocation": allocation},
    )

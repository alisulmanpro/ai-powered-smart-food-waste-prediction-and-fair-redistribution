from django.views.decorators.cache import never_cache
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout

from django.db import models
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Organization, Allocation
from .forms import AllocationForm, AllocationOverrideForm


@never_cache
def home(request):
    if request.user.is_authenticated:
        return redirect("frontend:dashboard")

    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        user = authenticate(request, username=email, password=password)



        if user is not None and user.is_active and user.is_staff:
            login(request, user)
            return redirect("frontend:dashboard")

        messages.error(request, "We couldn’t verify those details. Please check your email and password, then try again.")

    return render(request, "frontend/home.html")


@never_cache
@login_required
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

@never_cache
@login_required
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


@never_cache
@login_required
def organization_detail(request, pk):
    organization = get_object_or_404(Organization, pk=pk)
    return render(
        request,
        "frontend/organization_detail.html",
        {"organization": organization},
    )


@require_POST
@never_cache
@login_required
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

@never_cache
@login_required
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


@never_cache
@login_required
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


@never_cache
@login_required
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
@never_cache
@login_required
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


@never_cache
@login_required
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


# ==================================================
# FOOD COLLECTIONS
# ==================================================

import csv
import io
from decimal import Decimal, InvalidOperation

from django.db.models import Sum, Count
from django.utils.dateparse import parse_datetime
from django.utils.timezone import make_aware, is_naive
from django.http import HttpResponse

from django.views.decorators.http import require_POST

from .models import AuditLog, HistoricalImport, PlatformSettings
from .forms import PlatformSettingsForm


def record_audit(request, action, description, entity_type="", entity_id=None):
    AuditLog.objects.create(
        actor=request.user if request.user.is_authenticated else None,
        action=action,
        description=description,
        entity_type=entity_type,
        entity_id=entity_id,
    )


@never_cache
@login_required
def collections(request):
    records = Allocation.objects.select_related(
        "donor", "receiver"
    ).filter(status__in=["approved", "completed"])

    status_filter = request.GET.get("status", "all")
    if status_filter in ["approved", "completed"]:
        records = records.filter(status=status_filter)

    context = {
        "collections": records,
        "status_filter": status_filter,
        "scheduled_count": Allocation.objects.filter(status="approved").count(),
        "completed_count": Allocation.objects.filter(status="completed").count(),
    }
    return render(request, "frontend/collections.html", context)


@require_POST
@never_cache
@login_required
def complete_collection(request, pk):
    allocation = get_object_or_404(Allocation, pk=pk)

    if allocation.status != "approved":
        messages.error(request, "Only approved allocations can be completed.")
    else:
        allocation.status = "completed"
        allocation.reviewed_at = timezone.now()
        allocation.save(update_fields=["status", "reviewed_at"])
        record_audit(
            request,
            "Collection completed",
            f"Collection for {allocation.food_item} was marked completed.",
            "Allocation",
            allocation.pk,
        )
        messages.success(request, "Collection marked as completed.")

    return redirect("frontend:collections")


# ==================================================
# DATA & INTELLIGENCE
# ==================================================

@never_cache
@login_required
def data_models(request):
    total_allocations = Allocation.objects.count()
    total_quantity = Allocation.objects.aggregate(
        total=Sum("quantity_kg")
    )["total"] or Decimal("0")

    context = {
        "organization_count": Organization.objects.count(),
        "verified_count": Organization.objects.filter(status="verified").count(),
        "allocation_count": total_allocations,
        "total_quantity": total_quantity,
        "pending_count": Organization.objects.filter(status="pending").count(),
        "completed_count": Allocation.objects.filter(status="completed").count(),
        "recent_imports": HistoricalImport.objects.all()[:5],
    }
    return render(request, "frontend/data_models.html", context)


@never_cache
@login_required
def model_details(request):
    context = {
        "models_info": [
            {
                "name": "Organization",
                "description": "Stores donor, receiver, NGO and volunteer profiles.",
                "fields": 9,
                "records": Organization.objects.count(),
                "purpose": "Organization management and verification",
            },
            {
                "name": "Allocation",
                "description": "Tracks food distribution between verified organizations.",
                "fields": 12,
                "records": Allocation.objects.count(),
                "purpose": "Food redistribution workflow",
            },
            {
                "name": "AuditLog",
                "description": "Records important administrative operations.",
                "fields": 7,
                "records": AuditLog.objects.count(),
                "purpose": "Accountability and activity history",
            },
            {
                "name": "HistoricalImport",
                "description": "Stores CSV import summaries and validation results.",
                "fields": 5,
                "records": HistoricalImport.objects.count(),
                "purpose": "Historical data ingestion",
            },
        ]
    }
    return render(request, "frontend/model_details.html", context)


# ==================================================
# HISTORICAL DATA IMPORT
# ==================================================

@never_cache
@login_required
def upload_data(request):
    if request.method == "POST":
        uploaded_file = request.FILES.get("file")

        if not uploaded_file:
            messages.error(request, "Please select a CSV file.")
            return redirect("frontend:upload_data")

        if not uploaded_file.name.lower().endswith(".csv"):
            messages.error(request, "Only CSV files are supported.")
            return redirect("frontend:upload_data")

        try:
            content = uploaded_file.read().decode("utf-8-sig")
            reader = csv.DictReader(io.StringIO(content))
        except (UnicodeDecodeError, csv.Error):
            messages.error(request, "The CSV file could not be read.")
            return redirect("frontend:upload_data")

        required = {
            "donor_email",
            "receiver_email",
            "food_item",
            "quantity_kg",
            "pickup_location",
            "scheduled_collection",
        }

        headers = set(reader.fieldnames or [])
        missing = required - headers

        if missing:
            messages.error(
                request,
                "Missing CSV columns: " + ", ".join(sorted(missing)),
            )
            return redirect("frontend:upload_data")

        imported = 0
        rejected = 0

        for row in reader:
            try:
                donor = Organization.objects.get(
                    email=row["donor_email"].strip(),
                    status="verified",
                )
                receiver = Organization.objects.get(
                    email=row["receiver_email"].strip(),
                    status="verified",
                )

                if donor.pk == receiver.pk:
                    raise ValueError("Donor and receiver must differ.")

                quantity = Decimal(row["quantity_kg"].strip())
                if quantity <= 0:
                    raise ValueError("Quantity must be positive.")

                scheduled = parse_datetime(
                    row["scheduled_collection"].strip()
                )
                if scheduled is None:
                    scheduled = datetime.fromisoformat(
                        row["scheduled_collection"].strip()
                    )

                if is_naive(scheduled):
                    scheduled = make_aware(scheduled)

                Allocation.objects.create(
                    donor=donor,
                    receiver=receiver,
                    food_item=row["food_item"].strip(),
                    quantity_kg=quantity,
                    pickup_location=row["pickup_location"].strip(),
                    scheduled_collection=scheduled,
                )
                imported += 1

            except (
                Organization.DoesNotExist,
                Organization.MultipleObjectsReturned,
                ValueError,
                InvalidOperation,
                KeyError,
                TypeError,
            ):
                rejected += 1

        history = HistoricalImport.objects.create(
            filename=uploaded_file.name,
            records_imported=imported,
            records_rejected=rejected,
            uploaded_by=request.user if request.user.is_authenticated else None,
        )

        record_audit(
            request,
            "Historical data imported",
            f"{uploaded_file.name}: {imported} imported, {rejected} rejected.",
            "HistoricalImport",
            history.pk,
        )

        messages.success(
            request,
            f"Import complete: {imported} imported, {rejected} rejected.",
        )
        return redirect("frontend:upload_data")

    return render(
        request,
        "frontend/upload_data.html",
        {"imports": HistoricalImport.objects.all()[:20]},
    )


# ==================================================
# PLATFORM SETTINGS
# ==================================================

@never_cache
@login_required
def platform_settings(request):
    instance = PlatformSettings.load()

    if request.method == "POST":
        form = PlatformSettingsForm(request.POST, instance=instance)
        if form.is_valid():
            saved = form.save()
            record_audit(
                request,
                "Platform settings updated",
                f"Settings for {saved.platform_name} were updated.",
                "PlatformSettings",
                saved.pk,
            )
            messages.success(request, "Platform settings saved successfully.")
            return redirect("frontend:platform_settings")
    else:
        form = PlatformSettingsForm(instance=instance)

    return render(
        request,
        "frontend/settings.html",
        {"form": form},
    )


# ==================================================
# AUDIT LOG
# ==================================================

@never_cache
@login_required
def audit_log(request):
    records = AuditLog.objects.select_related("actor").all()

    query = request.GET.get("q", "").strip()
    if query:
        records = records.filter(
            models.Q(action__icontains=query)
            | models.Q(description__icontains=query)
            | models.Q(entity_type__icontains=query)
        )

    return render(
        request,
        "frontend/audit_log.html",
        {"records": records, "search_query": query},
    )


@never_cache
@require_POST
def logout_view(request):
    logout(request)
    return redirect("frontend:home")

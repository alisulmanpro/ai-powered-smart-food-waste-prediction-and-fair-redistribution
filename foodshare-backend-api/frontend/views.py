from django.views.decorators.cache import never_cache
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.decorators import user_passes_test
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.urls import reverse
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.db import transaction
from django.http import HttpResponse, Http404

from django.db import models
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Organization, Allocation
from .forms import AllocationForm, AllocationOverrideForm, UserCreateForm, UserEditForm
from backend.accounts.models import UserProfile, UserControl, LoginAttempt, UserSession

User = get_user_model()


def staff_required(view):
    return user_passes_test(lambda user: user.is_active and user.is_staff, login_url="frontend:super_admin_login")(view)


def client_ip(request):
    return request.META.get("HTTP_X_FORWARDED_FOR", request.META.get("REMOTE_ADDR", "")).split(",")[0].strip() or None


def user_control(user):
    control, _ = UserControl.objects.get_or_create(user=user)
    return control


def user_is_allowed(user):
    return user.is_active and user_control(user).is_login_allowed()


def send_account_link(request, user, subject, message):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    link = request.build_absolute_uri(reverse("frontend:account_setup", kwargs={"uidb64": uid, "token": token}))
    send_mail(subject, message.format(link=link, email=user.email), None, [user.email], fail_silently=False)
    return link


@never_cache
def home(request):
    """Public FoodShare homepage."""
    return render(request, "frontend/home.html")


@never_cache
def super_admin_login(request):
    """Private staff login for the Super Admin console."""
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect("frontend:dashboard")
        logout(request)

    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        user = authenticate(request, username=email, password=password)

        if user is not None and user_is_allowed(user) and user.is_staff:
            login(request, user)
            LoginAttempt.objects.create(user=user, email=email, successful=True, ip_address=client_ip(request), user_agent=request.META.get("HTTP_USER_AGENT", ""))
            UserSession.objects.update_or_create(session_key=request.session.session_key, defaults={"user": user, "ip_address": client_ip(request), "user_agent": request.META.get("HTTP_USER_AGENT", ""), "revoked_at": None})
            return redirect("frontend:dashboard")

        LoginAttempt.objects.create(user=user if user else None, email=email, successful=False, failure_reason="Invalid credentials or account unavailable", ip_address=client_ip(request), user_agent=request.META.get("HTTP_USER_AGENT", ""))

        messages.error(
            request,
            "We couldn’t verify those details. Please check your email and password, then try again."
        )

    return render(request, "frontend/super_admin_login.html")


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
from datetime import timedelta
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


# ==================================================
# SUPER ADMIN: COMPLETE USER CONTROL
# ==================================================

@never_cache
@staff_required
def users(request):
    records = User.objects.select_related("user_profile", "user_control").all().order_by("-date_joined")
    query = request.GET.get("q", "").strip()
    role = request.GET.get("role", "all")
    status_filter = request.GET.get("status", "all")
    if query:
        records = records.filter(models.Q(email__icontains=query) | models.Q(username__icontains=query) | models.Q(first_name__icontains=query) | models.Q(last_name__icontains=query))
    if role in {choice[0] for choice in UserProfile.ROLE_CHOICES}:
        records = records.filter(user_profile__role=role)
    if status_filter == "inactive":
        records = records.filter(is_active=False)
    elif status_filter in {UserControl.STATUS_SUSPENDED, UserControl.STATUS_BANNED}:
        records = records.filter(user_control__status=status_filter)
    elif status_filter == "active":
        records = records.filter(is_active=True, user_control__status=UserControl.STATUS_ACTIVE)
    page = Paginator(records, 20).get_page(request.GET.get("page"))
    duplicate_phones = set(UserProfile.objects.exclude(phone="").values("phone").annotate(total=Count("id")).filter(total__gt=1).values_list("phone", flat=True))
    duplicate_ids = set(UserProfile.objects.filter(phone__in=duplicate_phones).values_list("user_id", flat=True))
    return render(request, "frontend/users.html", {"users": page, "query": query, "role": role, "status_filter": status_filter, "duplicate_ids": duplicate_ids})


@never_cache
@staff_required
def user_create(request):
    form = UserCreateForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            data = form.cleaned_data
            user = User.objects.create(username=data["email"], email=data["email"], first_name=data["first_name"], last_name=data["last_name"])
            user.set_unusable_password()
            user.is_staff = data["role"] == "admin"
            user.save(update_fields=["password", "is_staff"])
            UserProfile.objects.create(user=user, role=data["role"], phone=data["phone"], address=data["address"])
            UserControl.objects.create(user=user)
            record_audit(request, "User created", f"Created account for {user.email} with role {data['role']}.", "User", user.pk)
            link = send_account_link(request, user, "Set up your FoodShare account", "A FoodShare administrator created an account for {email}. Set your password here: {link}")
        messages.success(request, f"User created and setup link sent to {user.email}.")
        return redirect("frontend:user_detail", pk=user.pk)
    return render(request, "frontend/user_form.html", {"form": form, "page_title": "Create user"})


@never_cache
@staff_required
def user_detail(request, pk):
    account = get_object_or_404(User.objects.select_related("user_profile", "user_control"), pk=pk)
    history = LoginAttempt.objects.filter(user=account)[:25]
    sessions = UserSession.objects.filter(user=account, revoked_at__isnull=True)
    activity = AuditLog.objects.filter(entity_type="User", entity_id=account.pk)[:25]
    return render(request, "frontend/user_detail.html", {"account": account, "control": user_control(account), "history": history, "sessions": sessions, "activity": activity})


@never_cache
@staff_required
def user_edit(request, pk):
    account = get_object_or_404(User, pk=pk)
    profile = get_object_or_404(UserProfile, user=account)
    initial = {"first_name": account.first_name, "last_name": account.last_name, "email": account.email, "role": profile.role, "phone": profile.phone, "address": profile.address}
    form = UserEditForm(request.POST or None, user=account, initial=initial)
    if request.method == "POST" and form.is_valid():
        if account.is_superuser and form.cleaned_data["role"] != profile.role:
            form.add_error("role", "The primary superuser role cannot be changed here.")
        else:
            data = form.cleaned_data
            account.first_name, account.last_name, account.email, account.username = data["first_name"], data["last_name"], data["email"], data["email"]
            account.is_staff = data["role"] == "admin" or account.is_superuser
            account.save(update_fields=["first_name", "last_name", "email", "username", "is_staff"])
            profile.role, profile.phone, profile.address = data["role"], data["phone"], data["address"]
            profile.save(update_fields=["role", "phone", "address"])
            record_audit(request, "User profile updated", f"Updated profile and role for {account.email}.", "User", account.pk)
            messages.success(request, "User profile updated.")
            return redirect("frontend:user_detail", pk=pk)
    return render(request, "frontend/user_form.html", {"form": form, "page_title": "Edit user", "account": account})


@require_POST
@staff_required
def user_action(request, pk):
    account = get_object_or_404(User, pk=pk)
    action = request.POST.get("action")
    if account == request.user or account.is_superuser:
        messages.error(request, "This administrator account cannot be moderated from this screen.")
        return redirect("frontend:user_detail", pk=pk)
    control = user_control(account)
    if action == "activate":
        account.is_active = True; control.status = UserControl.STATUS_ACTIVE; control.suspension_until = None
        account.save(update_fields=["is_active"]); control.save(update_fields=["status", "suspension_until", "updated_at"])
    elif action == "deactivate":
        account.is_active = False; account.save(update_fields=["is_active"])
    elif action in {"suspend", "ban"}:
        control.status = UserControl.STATUS_SUSPENDED if action == "suspend" else UserControl.STATUS_BANNED
        control.moderation_reason = request.POST.get("reason", "").strip()
        control.suspension_until = timezone.now() + timedelta(days=7) if action == "suspend" else None
        control.save(update_fields=["status", "moderation_reason", "suspension_until", "updated_at"])
        account.is_active = True; account.save(update_fields=["is_active"])
    elif action == "verify-email":
        control.email_verified = True; control.save(update_fields=["email_verified", "updated_at"])
    elif action == "unverify-email":
        control.email_verified = False; control.save(update_fields=["email_verified", "updated_at"])
    elif action == "reset-link":
        send_account_link(request, account, "Reset your FoodShare password", "Use this secure FoodShare password reset link: {link}")
    elif action == "delete":
        record_audit(request, "User deleted", f"Deleted account {account.email}.", "User", account.pk)
        account.delete()
        messages.success(request, "User account deleted.")
        return redirect("frontend:users")
    else:
        messages.error(request, "Unknown user action.")
        return redirect("frontend:user_detail", pk=pk)
    record_audit(request, f"User {action}", f"{action.replace('-', ' ').title()} applied to {account.email}.", "User", account.pk)
    messages.success(request, "User action completed.")
    return redirect("frontend:user_detail", pk=pk)


@require_POST
@staff_required
def revoke_session(request, pk, session_id):
    account = get_object_or_404(User, pk=pk)
    tracked = get_object_or_404(UserSession, pk=session_id, user=account)
    from django.contrib.sessions.models import Session
    Session.objects.filter(session_key=tracked.session_key).delete()
    tracked.revoked_at = timezone.now(); tracked.save(update_fields=["revoked_at"])
    record_audit(request, "Session revoked", f"Revoked a session for {account.email}.", "User", account.pk)
    return redirect("frontend:user_detail", pk=pk)


@staff_required
def users_export(request):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="foodshare-users.csv"'
    writer = csv.writer(response); writer.writerow(["id", "email", "name", "role", "active", "status", "email_verified", "joined"])
    for account in User.objects.select_related("user_profile", "user_control").order_by("-date_joined"):
        control = getattr(account, "user_control", None)
        profile = getattr(account, "user_profile", None)
        writer.writerow([account.pk, account.email, account.get_full_name(), getattr(profile, "role", ""), account.is_active, getattr(control, "status", "active"), getattr(control, "email_verified", False), account.date_joined.isoformat()])
    record_audit(request, "Users exported", "Exported user accounts to CSV.", "User")
    return response


@never_cache
def account_setup(request, uidb64, token):
    try:
        account = User.objects.get(pk=force_str(urlsafe_base64_decode(uidb64)))
    except (User.DoesNotExist, ValueError, TypeError, OverflowError):
        raise Http404("Invalid account setup link")
    if not default_token_generator.check_token(account, token):
        raise Http404("This account setup link has expired or was already used")
    if request.method == "POST":
        password = request.POST.get("password", "")
        try:
            password_validation.validate_password(password, account)
        except Exception as error:
            return render(request, "frontend/account_setup.html", {"error": str(error), "account": account})
        account.set_password(password); account.save(update_fields=["password"])
        control = user_control(account); control.email_verified = True; control.save(update_fields=["email_verified", "updated_at"])
        return render(request, "frontend/account_setup.html", {"complete": True, "account": account})
    return render(request, "frontend/account_setup.html", {"account": account})


@never_cache
@require_POST
def logout_view(request):
    logout(request)
    return redirect("frontend:home")

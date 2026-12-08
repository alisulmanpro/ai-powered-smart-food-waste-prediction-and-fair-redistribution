from .models import Organization


def sidebar_counts(request):
    return {
        "pending_users_count": Organization.objects.filter(status="pending").count(),
    }

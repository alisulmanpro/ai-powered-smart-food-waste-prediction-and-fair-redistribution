from .models import Organization


def sidebar_counts(request):
    return {
        "pending_count": Organization.objects.filter(status="pending").count(),
    }

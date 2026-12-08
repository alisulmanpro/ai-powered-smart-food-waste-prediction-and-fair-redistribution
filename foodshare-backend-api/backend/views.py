from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def api_root(request):
    """
    FoodShare API directory.
    Public endpoint listing all available API modules.
    """

    return Response({
        "project": "FoodShare API",
        "version": "1.0",
        "description": "Food donation and allocation management API.",
        "documentation": {
            "authentication": "JWT Bearer Token",
            "login_endpoint": "/api/auth/login/",
            "token_usage": "Authorization: Bearer <access_token>"
        },
        "modules": {
            "accounts": {
                "description": "User registration, authentication and profiles.",
                "endpoints": {
                    "donor_registration": {
                        "url": "/api/auth/register/donor/",
                        "method": "POST",
                        "authentication": False
                    },
                    "recipient_registration": {
                        "url": "/api/auth/register/recipient/",
                        "method": "POST",
                        "authentication": False
                    },
                    "login": {
                        "url": "/api/auth/login/",
                        "method": "POST",
                        "authentication": False
                    },
                    "my_profile": {
                        "url": "/api/auth/me/",
                        "method": "GET",
                        "authentication": True
                    }
                }
            },
            "donations": {
                "description": "Create, list and manage food donations.",
                "endpoints": {
                    "donation_list_create": {
                        "url": "/api/donations/",
                        "method": ["GET", "POST"],
                        "authentication": True
                    },
                    "donation_detail": {
                        "url": "/api/donations/<id>/",
                        "method": ["GET", "PATCH"],
                        "authentication": True
                    }
                }
            },
            "recipients": {
                "description": "Recipient profiles and admin verification.",
                "endpoints": {
                    "my_profile": {
                        "url": "/api/recipients/me/",
                        "method": ["GET", "PATCH"],
                        "authentication": True
                    },
                    "recipient_list": {
                        "url": "/api/recipients/",
                        "method": "GET",
                        "authentication": "Admin only"
                    },
                    "verify_recipient": {
                        "url": "/api/recipients/<id>/verify/",
                        "method": "POST",
                        "authentication": "Admin only"
                    }
                }
            },
            "allocations": {
                "description": "Admin allocation and allocation tracking.",
                "endpoints": {
                    "allocation_list_create": {
                        "url": "/api/allocations/",
                        "method": ["GET", "POST"],
                        "authentication": True,
                        "create_permission": "Admin only"
                    },
                    "allocation_detail": {
                        "url": "/api/allocations/<id>/",
                        "method": "GET",
                        "authentication": True
                    }
                }
            }
        },
        "status": "operational"
    })

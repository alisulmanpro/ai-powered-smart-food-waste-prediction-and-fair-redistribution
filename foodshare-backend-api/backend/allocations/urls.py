from django.urls import path
from .views import (
    AllocationListCreateAPIView,
    AllocationDetailAPIView,
)

urlpatterns = [
    path("", AllocationListCreateAPIView.as_view(), name="allocation-list-create"),
    path("<int:pk>/", AllocationDetailAPIView.as_view(), name="allocation-detail"),
]

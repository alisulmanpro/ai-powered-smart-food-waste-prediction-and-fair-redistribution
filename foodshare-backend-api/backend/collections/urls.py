from django.urls import path
from .views import CollectionListCreateAPIView, CollectionDetailAPIView, CollectionStatusAPIView, CollectionReorderAPIView
urlpatterns = [path("", CollectionListCreateAPIView.as_view(), name="collection-list-create"), path("<int:pk>/", CollectionDetailAPIView.as_view(), name="collection-detail"), path("<int:pk>/status/", CollectionStatusAPIView.as_view(), name="collection-status"), path("<int:pk>/order/", CollectionReorderAPIView.as_view(), name="collection-order")]

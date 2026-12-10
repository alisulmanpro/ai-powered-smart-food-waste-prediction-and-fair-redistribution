from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Notification
from .serializers import NotificationSerializer
class NotificationListAPIView(generics.ListAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user, archived_at__isnull=True)
class NotificationDetailAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user)
class MarkAllReadAPIView(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request):
        count = Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
        return Response({"marked_read": count})
class UnreadCountAPIView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        return Response({"unread_count": Notification.objects.filter(recipient=request.user, is_read=False, archived_at__isnull=True).count()})


class MarkReadAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
        notification.is_read = True
        notification.save(update_fields=["is_read"])
        return Response(NotificationSerializer(notification).data)
class ArchiveNotificationAPIView(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request, pk):
        notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
        notification.archived_at = timezone.now()
        notification.save(update_fields=["archived_at"])
        return Response(status=204)

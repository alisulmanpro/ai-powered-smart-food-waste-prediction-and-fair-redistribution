from rest_framework import serializers
from .models import Notification
class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = "id event title message data is_read archived_at created_at".split()
        read_only_fields = ["id", "event", "title", "message", "data", "created_at"]

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from .models import Notification

User = get_user_model()

class NotificationAPITests(APITestCase):
    def test_notifications_are_user_scoped_and_can_be_marked_read(self):
        user = User.objects.create_user(username="a@example.com", email="a@example.com", password="TestPassword123!")
        other = User.objects.create_user(username="b@example.com", email="b@example.com", password="TestPassword123!")
        notification = Notification.objects.create(recipient=user, event="test", title="Test", message="Hello")
        Notification.objects.create(recipient=other, event="test", title="Private", message="No")
        self.client.force_authenticate(user)
        response = self.client.get("/api/notifications/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        response = self.client.post(f"/api/notifications/{notification.pk}/read/")
        self.assertEqual(response.status_code, 200)
        notification.refresh_from_db()
        self.assertTrue(notification.is_read)

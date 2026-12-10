from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from .models import UserProfile, UserControl

User = get_user_model()

class AccountAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="user@example.com", email="user@example.com", password="TestPassword123!")
        UserProfile.objects.create(user=self.user, role="donor")
        self.client.force_authenticate(self.user)

    def test_user_can_update_own_profile(self):
        response = self.client.patch("/api/auth/me/", {"phone": "123"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["phone"], "123")

    def test_non_admin_cannot_manage_users(self):
        response = self.client.patch("/api/auth/users/1/manage/", {"role": "admin"}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_suspended_user_cannot_login(self):
        UserControl.objects.create(user=self.user, status=UserControl.STATUS_SUSPENDED)
        self.client.force_authenticate(user=None)
        response = self.client.post("/api/auth/login/", {"email": self.user.email, "password": "TestPassword123!"}, format="json")
        self.assertEqual(response.status_code, 401)

# Create your tests here.

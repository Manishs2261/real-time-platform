from django.test import TestCase

# Create your tests here.
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class AccountAPITests(APITestCase):

    def test_register_user(self):
        res = self.client.post(
            "/api/account/register/",
            {
                "first_name": "Aman",
                "last_name": "Verma",
                "email": "aman@example.com",
                "password": "StrongPassword123",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(email="aman@example.com")
        # Password plain text me save nahi hona chahiye
        self.assertTrue(user.check_password("StrongPassword123"))

    def test_login_and_refresh_token(self):
        User.objects.create_user(
            email="test@example.com",
            password="Password123",
            first_name="Test",
        )

        login_res = self.client.post(
            "/api/account/token/",
            {"email": "test@example.com", "password": "Password123"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        self.assertIn("access", login_res.data)
        self.assertIn("refresh", login_res.data)

        refresh_res = self.client.post(
            "/api/account/token/refresh/",
            {"refresh": login_res.data["refresh"]},
            format="json",
        )
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        self.assertIn("access", refresh_res.data)

    def test_profile_requires_authentication(self):
        unauth_res = self.client.get("/api/account/profile/")
        self.assertEqual(unauth_res.status_code, status.HTTP_401_UNAUTHORIZED)

        user = User.objects.create_user(
            email="user@example.com",
            password="Password123",
            first_name="Riya",
        )
        self.client.force_authenticate(user=user)
        auth_res = self.client.get("/api/account/profile/")
        self.assertEqual(auth_res.status_code, status.HTTP_200_OK)
        self.assertEqual(auth_res.data["email"], "user@example.com")
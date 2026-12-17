from unittest.mock import MagicMock, patch
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from orders.models import Order

User = get_user_model()


class AccountSecurityTests(APITestCase):
    def setUp(self):
        cache.clear()

    @override_settings(FIREBASE_API_KEY="test-firebase-key")
    @patch("requests.post")
    def test_firebase_login_rejects_foreign_country_code_and_allows_india(self, mock_post):
        User.objects.create_user(
            username="user_9175550123",
            phone_number="9175550123",
            first_name="Indian Customer",
            role="user",
            is_verified=True,
        )

        # 1. Foreign +1 number with matching last 10 digits must be rejected
        foreign_resp = MagicMock()
        foreign_resp.status_code = 200
        foreign_resp.json.return_value = {"users": [{"phoneNumber": "+19175550123"}]}
        mock_post.return_value = foreign_resp

        res_foreign = self.client.post(
            reverse("firebase_verify"),
            {"id_token": "fake-foreign-token"},
            format="json",
        )
        self.assertEqual(res_foreign.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn("access_token", res_foreign.cookies)

        # 2. Genuine +91 number must still log in cleanly
        india_resp = MagicMock()
        india_resp.status_code = 200
        india_resp.json.return_value = {"users": [{"phoneNumber": "+919175550123"}]}
        mock_post.return_value = india_resp

        res_india = self.client.post(
            reverse("firebase_verify"),
            {"id_token": "fake-india-token"},
            format="json",
        )
        self.assertEqual(res_india.status_code, status.HTTP_200_OK)
        self.assertIn("access_token", res_india.cookies)

        # 3. Foreign 10-digit E.164 (+65 Singapore) must NOT match Indian user 6591234567
        User.objects.create_user(
            username="user_6591234567",
            phone_number="6591234567",
            first_name="Indian 659 User",
            role="user",
            is_verified=True,
        )
        sg_resp = MagicMock()
        sg_resp.status_code = 200
        sg_resp.json.return_value = {"users": [{"phoneNumber": "+6591234567"}]}
        mock_post.return_value = sg_resp

        res_sg = self.client.post(
            reverse("firebase_verify"),
            {"id_token": "fake-sg-token"},
            format="json",
        )
        self.assertEqual(res_sg.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn("access_token", res_sg.cookies)

        # 4. Genuine +916591234567 must log in cleanly
        in_659_resp = MagicMock()
        in_659_resp.status_code = 200
        in_659_resp.json.return_value = {"users": [{"phoneNumber": "+916591234567"}]}
        mock_post.return_value = in_659_resp

        res_in_659 = self.client.post(
            reverse("firebase_verify"),
            {"id_token": "fake-in-659-token"},
            format="json",
        )
        self.assertEqual(res_in_659.status_code, status.HTTP_200_OK)
        self.assertIn("access_token", res_in_659.cookies)

    def test_unauthenticated_send_otp_and_signup_cannot_overwrite_verified_profile(self):
        customer = User.objects.create_user(
            username="user_9876543210",
            phone_number="9876543210",
            first_name="Real Owner",
            email="owner@example.com",
            role="user",
            is_verified=True,
        )

        # 1. Anonymous send-otp must NOT mark verified user as unverified
        res_otp = self.client.post(
            reverse("send_otp"),
            {"phone_number": "9876543210"},
            format="json",
        )
        self.assertEqual(res_otp.status_code, status.HTTP_200_OK)
        customer.refresh_from_db()
        self.assertTrue(customer.is_verified)

        # 2. Anonymous signup for existing verified phone is rejected (400) and leaves profile & is_verified intact
        res_signup_existing = self.client.post(
            reverse("user_signup"),
            {
                "full_name": "Attacker Name",
                "phone_number": "9876543210",
                "email": "attacker@evil.com",
            },
            format="json",
        )
        self.assertEqual(res_signup_existing.status_code, status.HTTP_400_BAD_REQUEST)
        customer.refresh_from_db()
        self.assertEqual(customer.first_name, "Real Owner")
        self.assertEqual(customer.email, "owner@example.com")
        self.assertTrue(customer.is_verified)

        # 3. Legacy customer with is_verified=False and an Order returns 200 and nothing changed
        legacy_customer = User.objects.create_user(
            username="user_9988776655",
            phone_number="9988776655",
            first_name="Legacy Owner",
            email="legacy@example.com",
            role="user",
            is_verified=False,
        )
        Order.objects.create(
            user=legacy_customer,
            customer_name="Legacy Owner",
            customer_phone="9988776655",
            delivery_address="Kochi",
            total_price=250,
        )
        res_legacy = self.client.post(
            reverse("user_signup"),
            {
                "full_name": "Hijacked Name",
                "phone_number": "9988776655",
                "email": "hijack@evil.com",
            },
            format="json",
        )
        self.assertEqual(res_legacy.status_code, status.HTTP_200_OK)
        legacy_customer.refresh_from_db()
        self.assertEqual(legacy_customer.first_name, "Legacy Owner")
        self.assertEqual(legacy_customer.email, "legacy@example.com")
        self.assertFalse(legacy_customer.is_verified)

        # 3b. Staff/admin/delivery stays 403
        User.objects.create_user(
            username="staff_9000000001",
            phone_number="9000000001",
            first_name="Staff User",
            role="employee",
            is_staff=True,
        )
        res_staff = self.client.post(
            reverse("user_signup"),
            {"full_name": "Test", "phone_number": "9000000001", "email": "t@e.com"},
            format="json",
        )
        self.assertEqual(res_staff.status_code, status.HTTP_403_FORBIDDEN)

        # 4. Brand new user signup twice -> both 200, stored name/email unchanged on second call, followed by +91 Firebase login works
        cache.clear()
        res_signup_new_1 = self.client.post(
            reverse("user_signup"),
            {
                "full_name": "New Customer",
                "phone_number": "9111222333",
                "email": "new@example.com",
            },
            format="json",
        )
        self.assertEqual(res_signup_new_1.status_code, status.HTTP_200_OK)
        res_signup_new_2 = self.client.post(
            reverse("user_signup"),
            {
                "full_name": "Different Name",
                "phone_number": "9111222333",
                "email": "different@example.com",
            },
            format="json",
        )
        self.assertEqual(res_signup_new_2.status_code, status.HTTP_200_OK)
        new_user = User.objects.get(phone_number="9111222333")
        self.assertEqual(new_user.first_name, "New Customer")
        self.assertEqual(new_user.email, "new@example.com")

        with override_settings(FIREBASE_API_KEY="test-firebase-key"), patch("requests.post") as mock_post:
            new_fb_resp = MagicMock()
            new_fb_resp.status_code = 200
            new_fb_resp.json.return_value = {"users": [{"phoneNumber": "+919111222333"}]}
            mock_post.return_value = new_fb_resp

            res_fb = self.client.post(
                reverse("firebase_verify"),
                {"id_token": "fake-new-token"},
                format="json",
            )
            self.assertEqual(res_fb.status_code, status.HTTP_200_OK)
            self.assertIn("access_token", res_fb.cookies)

    def test_rate_limit_cannot_be_bypassed_with_spoofed_xff_behind_nginx(self):
        User.objects.create_user(
            username="admin_9999888877",
            phone_number="9999888877",
            password="CorrectPassword123!",
            role="admin",
            is_staff=True,
        )

        # Behind 1 Nginx proxy (NUM_PROXIES=1), Nginx appends the real client IP on the right:
        # X-Forwarded-For: <spoofed_client_ip>, <real_client_ip>
        statuses = []
        for i in range(60):
            res = self.client.post(
                reverse("staff_admin_login"),
                {"username": "9999888877", "password": "WrongPassword!"},
                format="json",
                HTTP_X_FORWARDED_FOR=f"10.0.0.{i + 1}, 203.0.113.50",
                REMOTE_ADDR="127.0.0.1",
            )
            statuses.append(res.status_code)

        self.assertIn(status.HTTP_429_TOO_MANY_REQUESTS, statuses)
        self.assertEqual(statuses[-1], status.HTTP_429_TOO_MANY_REQUESTS)

        # A different real client IP behind Nginx still gets its own separate throttle bucket
        res_other_ip = self.client.post(
            reverse("staff_admin_login"),
            {"username": "9999888877", "password": "WrongPassword!"},
            format="json",
            HTTP_X_FORWARDED_FOR="10.0.0.99, 203.0.113.99",
            REMOTE_ADDR="127.0.0.1",
        )
        self.assertNotEqual(res_other_ip.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

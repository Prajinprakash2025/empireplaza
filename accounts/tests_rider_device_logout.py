from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import CustomUser, DeliveryBoyProfile
from accounts.views import get_tokens_for_user


class RiderReplacedDeviceLogoutTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = CustomUser.objects.create_user(
            username='rider1', password='test-only-Pass1', phone_number='9000000011', role='delivery_boy'
        )
        self.profile, _ = DeliveryBoyProfile.objects.get_or_create(user=self.user)
        self.profile.is_on_duty = True
        self.profile.active_session_token = 'new-phone'
        self.profile.save()

    def client_for(self, device_token):
        tokens = get_tokens_for_user(self.user)
        client = APIClient()
        client.cookies['access_token'] = str(tokens.access_token)
        client.cookies['refresh_token'] = str(tokens)
        if device_token:
            client.cookies['delivery_session_token'] = device_token
        return client

    def assert_new_phone_untouched(self, new_phone):
        self.user.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertEqual(self.user.token_version, 1)
        self.assertTrue(self.profile.is_on_duty)
        self.assertEqual(self.profile.active_session_token, 'new-phone')
        self.assertEqual(new_phone.get('/api/delivery/profile').status_code, 200)

    def test_old_phone_logout_leaves_new_phone_logged_in(self):
        new_phone = self.client_for('new-phone')
        old_phone = self.client_for('old-phone')
        response = old_phone.post('/api/accounts/logout')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.cookies['access_token'].value, '')
        self.assertEqual(response.cookies['refresh_token'].value, '')
        self.assert_new_phone_untouched(new_phone)

    def test_logout_without_device_cookie_leaves_new_phone_logged_in(self):
        new_phone = self.client_for('new-phone')
        response = self.client_for(None).post('/api/accounts/logout')
        self.assertEqual(response.status_code, 200)
        self.assert_new_phone_untouched(new_phone)

    def test_current_phone_logout_still_logs_out(self):
        new_phone = self.client_for('new-phone')
        self.assertEqual(new_phone.post('/api/accounts/logout').status_code, 200)
        self.user.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertEqual(self.user.token_version, 2)
        self.assertFalse(self.profile.is_on_duty)
        self.assertIsNone(self.profile.active_session_token)

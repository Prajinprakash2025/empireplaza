from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.response import Response
from rest_framework.test import APIClient

from orders.models import Order

from .models import Delivery


class CallRiderTests(TestCase):
    def setUp(self):
        cache.clear()
        User = get_user_model()
        self.customer = User.objects.create(username='cust', phone_number='9000000011')
        self.other = User.objects.create(username='other', phone_number='9000000012')
        self.rider = User.objects.create(
            username='rider', phone_number='9000000013', role='delivery_boy'
        )
        self.order = Order.objects.create(
            user=self.customer, customer_name='C', customer_phone='9999999999',
            delivery_address='x', status='out_for_delivery',
        )
        Delivery.objects.create(order=self.order, delivery_boy=self.rider, status='assigned')
        self.client = APIClient()
        self.client.force_authenticate(self.customer)
        self.url = f'/api/delivery/orders/{self.order.id}/call-rider'

    @patch('delivery.views._connect_masked_call', return_value=Response({'ok': True}))
    def test_rings_the_account_number_not_the_address_number(self, connect):
        self.assertEqual(self.client.post(self.url).status_code, 200)
        connect.assert_called_once_with('9000000011', '9000000013')

    @patch('delivery.views._connect_masked_call', return_value=Response({'ok': True}))
    def test_other_customer_cannot_call(self, connect):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.post(self.url).status_code, 404)
        connect.assert_not_called()

    @patch('delivery.views._connect_masked_call', return_value=Response({'ok': True}))
    def test_only_while_out_for_delivery(self, connect):
        for state in ('preparing', 'ready_for_pickup', 'delivered', 'cancelled'):
            Order.objects.filter(pk=self.order.pk).update(status=state)
            self.assertEqual(self.client.post(self.url).status_code, 404, state)
        connect.assert_not_called()

    @patch('delivery.views._connect_masked_call', return_value=Response({'ok': True}))
    def test_cooldown(self, connect):
        self.assertEqual(self.client.post(self.url).status_code, 200)
        self.assertEqual(self.client.post(self.url).status_code, 429)
        self.assertEqual(connect.call_count, 1)

    @override_settings(EXOTEL_ACCOUNT_SID='', EXOTEL_API_KEY='')
    def test_not_configured(self):
        self.assertEqual(self.client.post(self.url).status_code, 503)

    def test_customer_never_receives_rider_number(self):
        response = self.client.get(f'/api/orders/my-orders/{self.order.id}')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('9000000013', str(response.data))

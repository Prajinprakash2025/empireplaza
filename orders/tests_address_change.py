from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import Address
from settings.models import SiteSetting

from . import address_change
from .models import Order


@patch('orders.address_change.trigger_order_event')
class OrderAddressChangeTests(TestCase):
    def setUp(self):
        SiteSetting.objects.all().delete()
        self.settings_row = SiteSetting.objects.create(
            latitude=9.9676, longitude=76.3040, delivery_radius=5,
            base_delivery_charge=20, base_delivery_distance=2, per_km_charge=10,
        )
        User = get_user_model()
        self.user = User.objects.create(username='c1', phone_number='9000000001')
        self.other = User.objects.create(username='c2', phone_number='9000000002')
        self.home = self.make_address(self.user, 'Home street', 9.9680)
        self.work = self.make_address(self.user, 'Work street', 9.9700)
        self.pricey = self.make_address(self.user, 'Pricey street', 9.9950)
        self.far = self.make_address(self.user, 'Far street', 10.1500)
        self.no_pin = self.make_address(self.user, 'No pin street', None)
        self.order = Order.objects.create(
            user=self.user, customer_name='Test', customer_phone='9000000001',
            delivery_address=address_change.address_snapshot(self.home),
            delivery_latitude=9.9680, delivery_longitude=76.3040,
            total_price=Decimal('320.00'), delivery_fee=Decimal('20.00'),
            status='preparing', payment_status='completed',
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.url = f'/api/orders/my-orders/{self.order.id}/address'

    def make_address(self, user, line, lat):
        return Address.objects.create(
            user=user, full_name='Test', phone_number='9000000001',
            address_line=line, city='Kochi', state='Kerala', pincode='682020',
            latitude=lat, longitude=76.3040 if lat else None,
        )

    def change_to(self, address):
        return self.client.post(self.url, {'address_id': address.id}, format='json')

    def test_change_while_cooking(self, event):
        response = self.change_to(self.work)
        self.assertEqual(response.status_code, 200, response.data)
        self.order.refresh_from_db()
        self.assertIn('Work street', self.order.delivery_address)
        self.assertEqual(self.order.delivery_latitude, 9.9700)
        self.assertIn('Home street', self.order.address_history[0]['delivery_address'])
        self.assertEqual(self.order.total_price, Decimal('320.00'))
        self.assertEqual(self.order.delivery_fee, Decimal('20.00'))
        event.assert_called_once()

    def test_change_when_ready_for_pickup(self, event):
        Order.objects.filter(pk=self.order.pk).update(status='ready_for_pickup')
        self.assertEqual(self.change_to(self.work).status_code, 200)

    def test_blocked_after_pickup_delivery_or_cancel(self, event):
        for state in ('out_for_delivery', 'delivered', 'cancelled'):
            Order.objects.filter(pk=self.order.pk).update(status=state)
            self.assertEqual(self.change_to(self.work).status_code, 400, state)
        self.order.refresh_from_db()
        self.assertIn('Home street', self.order.delivery_address)

    def test_outside_radius(self, event):
        response = self.change_to(self.far)
        self.assertEqual(response.status_code, 400)
        self.assertIn('Outside', response.data['error'])

    def test_higher_fee(self, event):
        response = self.change_to(self.pricey)
        self.assertEqual(response.status_code, 400)
        self.assertIn('higher', response.data['error'])

    def test_address_without_pin(self, event):
        response = self.change_to(self.no_pin)
        self.assertEqual(response.status_code, 400)
        self.assertIn('pin', response.data['error'])

    def test_someone_elses_address(self, event):
        theirs = self.make_address(self.other, 'Their street', 9.9690)
        self.assertEqual(self.change_to(theirs).status_code, 404)

    def test_someone_elses_order(self, event):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.change_to(self.work).status_code, 404)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_anonymous(self, event):
        self.client.force_authenticate(None)
        self.assertIn(self.change_to(self.work).status_code, (401, 403))

    def test_max_two_changes(self, event):
        self.assertEqual(self.change_to(self.work).status_code, 200)
        self.assertEqual(self.change_to(self.home).status_code, 200)
        response = self.change_to(self.work)
        self.assertEqual(response.status_code, 400)
        self.assertIn('already changed', response.data['error'])

    def test_pickup_wins_the_race(self, event):
        real_check = address_change.check_address

        def rider_accepts_meanwhile(*args):
            result = real_check(*args)
            Order.objects.filter(pk=self.order.pk).update(status='out_for_delivery')
            return result

        with patch('orders.address_change.check_address', side_effect=rider_accepts_meanwhile):
            response = self.change_to(self.work)
        self.assertEqual(response.status_code, 409)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'out_for_delivery')
        self.assertIn('Home street', self.order.delivery_address)

    def test_options_list(self, event):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        by_id = {a['id']: a for a in response.data['data']['addresses']}
        self.assertTrue(by_id[self.work.id]['allowed'])
        self.assertTrue(by_id[self.home.id]['is_current'])
        self.assertFalse(by_id[self.far.id]['allowed'])
        self.assertFalse(by_id[self.pricey.id]['allowed'])
        self.assertFalse(by_id[self.no_pin.id]['allowed'])

from decimal import Decimal
from types import SimpleNamespace
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from settings.models import SiteSetting
from .distance_utils import calculate_delivery_fee


class DeliveryFeeZeroHandlingTests(TestCase):
    def test_zero_base_and_zero_per_km_returns_zero_across_distances(self):
        cfg = SimpleNamespace(
            free_delivery_threshold=None,
            base_delivery_charge=Decimal("0.00"),
            base_delivery_distance=1.0,
            per_km_charge=Decimal("0.00"),
        )
        self.assertEqual(calculate_delivery_fee(0.0, Decimal("100.00"), cfg), Decimal("0.00"))
        self.assertEqual(calculate_delivery_fee(0.8, Decimal("100.00"), cfg), Decimal("0.00"))
        self.assertEqual(calculate_delivery_fee(3.0, Decimal("100.00"), cfg), Decimal("0.00"))

    def test_base_five_and_zero_per_km_at_three_km(self):
        cfg = SimpleNamespace(
            free_delivery_threshold=None,
            base_delivery_charge=Decimal("5.00"),
            base_delivery_distance=1.0,
            per_km_charge=Decimal("0.00"),
        )
        self.assertEqual(calculate_delivery_fee(3.0, Decimal("100.00"), cfg), Decimal("5.00"))

    def test_standard_base_twenty_and_per_km_ten_at_three_km(self):
        cfg = SimpleNamespace(
            free_delivery_threshold=None,
            base_delivery_charge=Decimal("20.00"),
            base_delivery_distance=1.0,
            per_km_charge=Decimal("10.00"),
        )
        self.assertEqual(calculate_delivery_fee(3.0, Decimal("100.00"), cfg), Decimal("40.00"))

    def test_none_values_still_use_defaults(self):
        cfg = SimpleNamespace(
            free_delivery_threshold=None,
            base_delivery_charge=None,
            base_delivery_distance=None,
            per_km_charge=None,
        )
        self.assertEqual(calculate_delivery_fee(3.0, Decimal("100.00"), cfg), Decimal("40.00"))


class DeliveryEstimateAPIZeroTests(APITestCase):
    def test_delivery_estimate_api_preserves_zero_charges(self):
        SiteSetting.objects.create(
            restaurant_name="Empire Plaza",
            base_delivery_charge=Decimal("0.00"),
            base_delivery_distance=1.0,
            per_km_charge=Decimal("0.00"),
            delivery_radius=5.0,
            latitude=9.96,
            longitude=76.30,
        )
        res = self.client.get(reverse("delivery-estimate"), {"lat": "9.97", "lng": "76.30"})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        data = res.json()["data"]
        self.assertEqual(data["base_delivery_charge"], 0.0)
        self.assertEqual(data["per_km_charge"], 0.0)
        self.assertEqual(data["delivery_fee"], 0.0)

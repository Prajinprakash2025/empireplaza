from rest_framework import serializers
from .models import Delivery
from orders.serializers import OrderReadSerializer


class RiderOrderReadSerializer(OrderReadSerializer):
    """Masks customer_phone so delivery riders never see the customer's real number."""
    customer_phone = serializers.SerializerMethodField()

    def get_customer_phone(self, obj):
        phone = str(getattr(obj, 'customer_phone', '') or '')
        return f"******{phone[-4:]}" if len(phone) >= 4 else "******"


class DeliverySerializer(serializers.ModelSerializer):
    order_details = RiderOrderReadSerializer(source='order', read_only=True)
    delivery_boy_phone = serializers.ReadOnlyField(source='delivery_boy.phone_number')

    class Meta:
        model = Delivery
        fields = ['id', 'order', 'order_details', 'delivery_boy_phone', 'status', 'assigned_at', 'delivered_at']

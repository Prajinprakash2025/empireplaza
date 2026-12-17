"""
Customer-initiated delivery address change for an order that has not left the restaurant.

Rules (all enforced here, never trusted from the client):
- only the order's owner
- only before a rider picks the order up (AcceptDeliveryView moves it to out_for_delivery)
- at most MAX_ADDRESS_CHANGES times
- the new address must have a map pin inside the delivery radius
- the new address must not cost more to deliver to than what the customer already paid
"""
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Address
from settings.models import SiteSetting

from .distance_utils import calculate_delivery_fee, calculate_haversine_distance_km
from .models import Order
from .pusher_utils import trigger_order_event
from .serializers import OrderReadSerializer

CHANGEABLE_STATUSES = ('pending', 'preparing', 'ready_for_pickup')
MAX_ADDRESS_CHANGES = 2


def order_block_reason(order):
    if order.status == 'out_for_delivery':
        return "Your food is already on the way, so the address can't be changed."
    if order.status not in CHANGEABLE_STATUSES:
        return "The address can't be changed for this order."
    if len(order.address_history or []) >= MAX_ADDRESS_CHANGES:
        return "You've already changed the address for this order. Please call the restaurant."
    return ''


def check_address(order, address, site_settings):
    """Returns (distance_km or None, reason). An empty reason means the address is allowed."""
    store_lat = getattr(site_settings, 'latitude', None)
    store_lng = getattr(site_settings, 'longitude', None)
    if not address.latitude or not address.longitude:
        return None, "Add a map pin to this address first"
    if not store_lat or not store_lng:
        return None, "Please call the restaurant to change the address"

    distance_km = calculate_haversine_distance_km(
        store_lat, store_lng, address.latitude, address.longitude
    )
    radius = float(site_settings.delivery_radius or 0)
    if radius > 0 and distance_km > radius:
        return distance_km, "Outside our delivery area"

    subtotal = order.total_price - order.delivery_fee
    new_fee = calculate_delivery_fee(distance_km, subtotal, site_settings)
    if new_fee > order.delivery_fee:
        return distance_km, "Delivery charge is higher here. Please call the restaurant"

    return distance_km, ''


def address_snapshot(address):
    return (
        f"{address.full_name}, {address.address_line}, "
        f"{address.city}, {address.state} - {address.pincode}"
    )


class OrderAddressChangeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        order = get_object_or_404(Order, pk=pk, user=request.user)
        blocked = order_block_reason(order)
        site_settings = SiteSetting.objects.first()

        options = []
        for address in Address.objects.filter(user=request.user):
            distance_km, reason = check_address(order, address, site_settings)
            options.append({
                'id': address.id,
                'address_type': getattr(address, 'address_type', '') or '',
                'full_name': address.full_name,
                'address_line': address.address_line,
                'city': address.city,
                'distance_km': distance_km,
                'is_current': address_snapshot(address) == order.delivery_address,
                'allowed': not blocked and not reason,
                'reason': reason,
            })

        return Response({
            'status': True,
            'data': {
                'can_change': not blocked,
                'reason': blocked,
                'changes_left': max(0, MAX_ADDRESS_CHANGES - len(order.address_history or [])),
                'addresses': options,
            },
        })

    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk, user=request.user)

        blocked = order_block_reason(order)
        if blocked:
            return self._reject(blocked)

        try:
            address_id = int(request.data.get('address_id'))
        except (TypeError, ValueError):
            return self._reject('Please choose an address.')

        address = Address.objects.filter(pk=address_id, user=request.user).first()
        if address is None:
            return self._reject('Address not found.', status.HTTP_404_NOT_FOUND)

        new_snapshot = address_snapshot(address)
        if new_snapshot == order.delivery_address:
            return self._reject('This is already the delivery address.')

        distance_km, reason = check_address(order, address, SiteSetting.objects.first())
        if reason:
            return self._reject(reason)

        now = timezone.now()
        history = list(order.address_history or []) + [{
            'changed_at': now.isoformat(),
            'customer_name': order.customer_name,
            'customer_phone': order.customer_phone,
            'delivery_address': order.delivery_address,
            'delivery_latitude': order.delivery_latitude,
            'delivery_longitude': order.delivery_longitude,
            'delivery_distance_km': order.delivery_distance_km,
        }]

        # Compare-and-set: if a rider accepted the order (or anything else touched it)
        # since we read it, no row matches and the change is refused.
        updated = Order.objects.filter(
            pk=order.pk,
            status__in=CHANGEABLE_STATUSES,
            updated_at=order.updated_at,
        ).update(
            customer_name=address.full_name,
            customer_phone=address.phone_number,
            delivery_address=new_snapshot,
            delivery_latitude=address.latitude,
            delivery_longitude=address.longitude,
            delivery_distance_km=distance_km,
            address_history=history,
            updated_at=now,
        )
        if not updated:
            order.refresh_from_db()
            return self._reject(
                order_block_reason(order) or 'The order was just updated. Please try again.',
                status.HTTP_409_CONFLICT,
            )

        order.refresh_from_db()
        order_data = OrderReadSerializer(order, context={'request': request}).data
        trigger_order_event('order-status-updated', order_data)

        return Response({
            'status': True,
            'message': 'Delivery address updated.',
            'data': order_data,
        })

    @staticmethod
    def _reject(message, code=status.HTTP_400_BAD_REQUEST):
        return Response({'status': False, 'error': message}, status=code)

from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import CustomUser, DeliveryBoyProfile,Address


User = get_user_model()

# 1. Update UserSerializer (first_name, email, name, read_only_fields):
class UserSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='first_name', read_only=True)
    full_name = serializers.CharField(source='first_name', read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'name', 'full_name', 'email', 'phone_number', 'role', 'address', 'is_verified']
        read_only_fields = ['id', 'phone_number', 'role', 'is_verified']


# 2. 🌟 NEW: Customer Sign Up Serializer:
class SignUpSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    phone_number = serializers.CharField(max_length=15)
    email = serializers.EmailField(required=False, allow_blank=True, allow_null=True)

    def validate_phone_number(self, value):
        user = User.objects.filter(phone_number=value, is_verified=True).first()
        if user:
            raise serializers.ValidationError("An account with this phone number already exists. Please Sign In.")
        return value

class SendOTPSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=15)
    role = serializers.CharField(max_length=20, required=False, default='user')
    username = serializers.CharField(max_length=150, required=False)

class VerifyOTPSerializer(serializers.Serializer):
    phone_number = serializers.CharField(max_length=15)
    otp = serializers.CharField(max_length=6)



class AdminUserSerializer(serializers.ModelSerializer):
    total_orders = serializers.IntegerField(read_only=True, default=0)
    total_spent = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True, default=0)
    last_order_date = serializers.DateTimeField(read_only=True, allow_null=True, default=None)
    customer_badge = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'employee_id', 'username', 'first_name', 'last_name',
            'email', 'phone_number', 'role', 'address', 'is_active',
            'total_orders', 'total_spent', 'last_order_date', 'customer_badge'
        ]

    def get_customer_badge(self, obj):
        orders_count = getattr(obj, 'total_orders', 0) or 0
        if orders_count >= 5:
            return 'VIP'
        elif orders_count >= 2:
            return 'REGULAR'
        elif orders_count >= 1:
            return 'NEW'
        return 'INACTIVE'

# Unified Login Serializer for Admin & Employee
class StaffLoginSerializer(serializers.Serializer):
    identifier = serializers.CharField(required=False, allow_blank=True)
    username = serializers.CharField(required=False, allow_blank=True)
    phone_number = serializers.CharField(required=False, allow_blank=True)
    email = serializers.CharField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, required=True)

    def validate(self, attrs):
        identifier = attrs.get('identifier') or attrs.get('phone_number') or attrs.get('username') or attrs.get('email')
        if not identifier:
            raise serializers.ValidationError({"identifier": "Please provide mobile number, username, or email."})
        attrs['identifier'] = identifier
        return attrs

class StaffCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ['id', 'employee_id', 'username', 'first_name', 'last_name', 'email', 'phone_number', 'password', 'role', 'address']

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            email=validated_data.get('email', ''),
            phone_number=validated_data['phone_number'],
            password=validated_data['password'],
            role=validated_data.get('role', 'employee'),
            address=validated_data.get('address', '')
        )
        return user

class StaffUpdateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'phone_number', 'role', 'address', 'password']
        extra_kwargs = {
            'username': {'required': False},
            'first_name': {'required': False},
            'last_name': {'required': False},
            'phone_number': {'required': False},
            'email': {'required': False},
            'role': {'required': False},
            'address': {'required': False},
        }

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class DeliveryBoyProfileSerializer(serializers.ModelSerializer):
    is_gps_active = serializers.SerializerMethodField()
    last_seen_seconds_ago = serializers.SerializerMethodField()
    gps_accuracy = serializers.SerializerMethodField()

    class Meta:
        model = DeliveryBoyProfile
        fields = [
            'vehicle_number', 'is_on_duty', 'is_busy', 
            'current_latitude', 'current_longitude', 'last_location_updated_at',
            'is_gps_active', 'last_seen_seconds_ago', 'gps_accuracy'
        ]

    def get_gps_accuracy(self, obj):
        from django.core.cache import cache
        try:
            return cache.get(f"rider_accuracy_{obj.user_id}")
        except Exception:
            return None

    def get_is_gps_active(self, obj):
        from django.utils import timezone
        if not obj.is_on_duty or obj.current_latitude is None or obj.current_longitude is None:
            return False
        if not obj.last_location_updated_at:
            return False
        return (timezone.now() - obj.last_location_updated_at).total_seconds() < 150

    def get_last_seen_seconds_ago(self, obj):
        from django.utils import timezone
        if not obj.last_location_updated_at:
            return None
        return int(max(0, (timezone.now() - obj.last_location_updated_at).total_seconds()))

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not data.get('is_gps_active'):
            data['last_known_latitude'] = data.get('current_latitude')
            data['last_known_longitude'] = data.get('current_longitude')
            data['current_latitude'] = None
            data['current_longitude'] = None
        return data


class DeliveryBoyUserSerializer(serializers.ModelSerializer):
    delivery_profile = DeliveryBoyProfileSerializer(read_only=True)
    today_km = serializers.SerializerMethodField()
    total_km = serializers.SerializerMethodField()
    total_deliveries = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = [
            'id', 'employee_id', 'username', 'first_name', 'last_name',
            'email', 'phone_number', 'role', 'address', 'delivery_profile',
            'today_km', 'total_km', 'total_deliveries'
        ]

    def get_today_km(self, obj):
        from django.utils import timezone
        from django.db.models import Sum
        today = timezone.localdate()
        total = obj.deliveries.filter(
            status='delivered',
            delivered_at__date=today
        ).aggregate(s=Sum('order__delivery_distance_km'))['s']
        return round(float(total or 0.0), 1)

    def get_total_km(self, obj):
        from django.db.models import Sum
        total = obj.deliveries.filter(
            status='delivered'
        ).aggregate(s=Sum('order__delivery_distance_km'))['s']
        return round(float(total or 0.0), 1)

    def get_total_deliveries(self, obj):
        return obj.deliveries.filter(status='delivered').count()


class DeliveryBoyCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True)
    vehicle_number = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = CustomUser
        fields = ['id', 'employee_id', 'username', 'first_name', 'last_name', 'email', 'phone_number', 'password', 'address', 'vehicle_number']

    def create(self, validated_data):
        vehicle_num = validated_data.pop('vehicle_number', '')
        user = CustomUser.objects.create_user(
            username=validated_data['username'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            email=validated_data.get('email', ''),
            phone_number=validated_data['phone_number'],
            password=validated_data['password'],
            role='delivery_boy',
            address=validated_data.get('address', '')
        )
        # Create DeliveryBoyProfile automatically
        DeliveryBoyProfile.objects.create(user=user, vehicle_number=vehicle_num)
        return user

from .models import ContactMessage


class ContactMessageCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = ['name', 'email', 'phone_number', 'subject', 'message']

class ContactMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = ['id', 'name', 'email', 'phone_number', 'subject', 'message', 'is_read', 'created_at']
        read_only_fields = ['id', 'name', 'email', 'phone_number', 'subject', 'message', 'created_at']


from .models import TableBooking  # <--- ഇമ്പോർട്ട് ചെയ്യുക

class TableBookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = TableBooking
        fields = [
            'id', 'customer_name', 'phone_number', 'email', 
            'number_of_guests', 'booking_date', 'booking_time', 
            'special_request', 'status', 'created_at'
        ]
        read_only_fields = ['id', 'status', 'created_at']


class TableBookingAdminUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = TableBooking
        fields = ['status']


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = [
            'id',
            'address_type',
            'full_name',
            'phone_number',
            'address_line',
            'city',
            'state',
            'pincode',
            'latitude',
            'longitude',
            'is_default',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
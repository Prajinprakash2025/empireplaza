from rest_framework import serializers
from .models import SiteSetting, OfferBanner


def resolve_media_url(request, image_field):
    if not image_field:
        return None
    try:
        url = image_field.url
    except Exception:
        return None
    if url.startswith('http://') or url.startswith('https://'):
        return url
    if request:
        return request.build_absolute_uri(url)
    from django.conf import settings
    base_url = getattr(settings, 'PUBLIC_MEDIA_URL', 'https://grandeplaza.com').rstrip('/')
    return f"{base_url}{url}"


class OfferBannerSerializer(serializers.ModelSerializer):
    imageUrl = serializers.SerializerMethodField()
    hideTextOverlay = serializers.BooleanField(source='hide_text_overlay', required=False)

    class Meta:
        model = OfferBanner
        fields = [
            'id',
            'title',
            'subtitle',
            'badge_text',
            'image',
            'imageUrl',
            'hide_text_overlay',
            'hideTextOverlay',
            'is_active',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_imageUrl(self, obj):
        return resolve_media_url(self.context.get('request'), obj.image)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        url = self.get_imageUrl(instance)
        data['image'] = url
        data['imageUrl'] = url
        data['badgeText'] = instance.badge_text
        data['hide_text_overlay'] = bool(instance.hide_text_overlay)
        data['hideTextOverlay'] = bool(instance.hide_text_overlay)
        data['isActive'] = instance.is_active
        data['createdAt'] = instance.created_at
        data['updatedAt'] = instance.updated_at
        return data


class SiteSettingSerializer(serializers.ModelSerializer):

    # Frontend variables -> Backend fields (Support both camelCase and snake_case)
    appName = serializers.CharField(
        source='restaurant_name',
        required=False,
        allow_blank=True,
        allow_null=True
    )
    restaurant_name = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    email = serializers.EmailField(
        source='email_address',
        required=False,
        allow_blank=True,
        allow_null=True
    )
    email_address = serializers.EmailField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    phone = serializers.CharField(
        source='phone_number',
        required=False,
        allow_blank=True,
        allow_null=True
    )
    phone_number = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    address = serializers.CharField(
        source='physical_address',
        required=False,
        allow_blank=True,
        allow_null=True
    )
    physical_address = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    type_address = serializers.CharField(
        source='address_type',
        required=False,
        allow_blank=True,
        allow_null=True
    )
    address_type = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    # Coordinates
    latitude = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        required=False,
        allow_null=True
    )

    longitude = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        required=False,
        allow_null=True
    )

    # Delivery Radius (Support both camelCase and snake_case)
    deliveryRadius = serializers.FloatField(
        required=False,
        allow_null=True
    )
    delivery_radius = serializers.FloatField(
        required=False,
        allow_null=True
    )

    # Delivery Rates & Fees
    baseDeliveryCharge = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        required=False,
        allow_null=True
    )
    base_delivery_charge = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        required=False,
        allow_null=True
    )

    baseDeliveryDistance = serializers.FloatField(
        required=False,
        allow_null=True
    )
    base_delivery_distance = serializers.FloatField(
        required=False,
        allow_null=True
    )

    perKmCharge = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        required=False,
        allow_null=True
    )
    per_km_charge = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        required=False,
        allow_null=True
    )

    freeDeliveryThreshold = serializers.DecimalField(
        max_digits=8,
        decimal_places=2,
        required=False,
        allow_null=True
    )
    free_delivery_threshold = serializers.DecimalField(
        max_digits=8,
        decimal_places=2,
        required=False,
        allow_null=True
    )

    footerDescription = serializers.CharField(
        source='footer_description',
        allow_blank=True,
        required=False,
        allow_null=True
    )
    footer_description = serializers.CharField(
        allow_blank=True,
        required=False,
        allow_null=True
    )

    # Automated Time & Manual Override
    openingTime = serializers.TimeField(
        required=False,
        allow_null=True,
        format='%H:%M:%S',
        input_formats=['%H:%M:%S', '%H:%M']
    )
    opening_time = serializers.TimeField(
        required=False,
        allow_null=True,
        format='%H:%M:%S',
        input_formats=['%H:%M:%S', '%H:%M']
    )

    closingTime = serializers.TimeField(
        required=False,
        allow_null=True,
        format='%H:%M:%S',
        input_formats=['%H:%M:%S', '%H:%M']
    )
    closing_time = serializers.TimeField(
        required=False,
        allow_null=True,
        format='%H:%M:%S',
        input_formats=['%H:%M:%S', '%H:%M']
    )

    isManuallyOpen = serializers.BooleanField(
        required=False
    )
    is_manually_open = serializers.BooleanField(
        required=False
    )
    isTemporarilyPaused = serializers.BooleanField(
        required=False
    )
    is_temporarily_paused = serializers.BooleanField(
        required=False
    )

    isCodEnabled = serializers.BooleanField(
        required=False
    )
    is_cod_enabled = serializers.BooleanField(
        required=False
    )

    offerBadgeText = serializers.CharField(
        source='offer_badge_text',
        required=False,
        allow_blank=True,
        allow_null=True
    )
    offer_badge_text = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    offerTitle = serializers.CharField(
        source='offer_title',
        required=False,
        allow_blank=True,
        allow_null=True
    )
    offer_title = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    offerSubtitle = serializers.CharField(
        source='offer_subtitle',
        required=False,
        allow_blank=True,
        allow_null=True
    )
    offer_subtitle = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    offer_banner_image = serializers.ImageField(
        required=False,
        allow_null=True
    )
    offerBannerImage = serializers.ImageField(
        source='offer_banner_image',
        required=False,
        allow_null=True
    )

    isOfferCardActive = serializers.BooleanField(
        source='is_offer_card_active',
        required=False
    )
    is_offer_card_active = serializers.BooleanField(
        required=False
    )

    celebrationMode = serializers.BooleanField(
        source='celebration_mode',
        required=False
    )
    celebration_mode = serializers.BooleanField(
        required=False
    )

    celebrationTheme = serializers.CharField(
        source='celebration_theme',
        required=False,
        allow_blank=True,
        allow_null=True
    )
    celebration_theme = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    isOpen = serializers.BooleanField(
        source='is_open',
        read_only=True
    )
    is_open = serializers.BooleanField(
        read_only=True
    )

    # Working Hours
    workingHours = serializers.DictField(
        child=serializers.CharField(
            allow_blank=True,
            allow_null=True
        ),
        write_only=True,
        required=False,
        allow_null=True
    )

    # Social Media
    socials = serializers.DictField(
        child=serializers.CharField(
            allow_blank=True,
            allow_null=True
        ),
        write_only=True,
        required=False,
        allow_null=True
    )

    class Meta:
        model = SiteSetting

        fields = [
            'appName',
            'restaurant_name',
            'email',
            'email_address',
            'phone',
            'phone_number',
            'address',
            'physical_address',
            'type_address',
            'address_type',
            'latitude',
            'longitude',
            'deliveryRadius',
            'delivery_radius',
            'baseDeliveryCharge',
            'base_delivery_charge',
            'baseDeliveryDistance',
            'base_delivery_distance',
            'perKmCharge',
            'per_km_charge',
            'freeDeliveryThreshold',
            'free_delivery_threshold',
            'prep_time_minutes',
            'minutes_per_km',
            'extra_delivery_minutes',
            'footerDescription',
            'footer_description',
            'workingHours',
            'socials',
            'openingTime',
            'opening_time',
            'closingTime',
            'closing_time',
            'isManuallyOpen',
            'is_manually_open',
            'isTemporarilyPaused',
            'is_temporarily_paused',
            'isOpen',
            'is_open',
            'isCodEnabled',
            'is_cod_enabled',
            'offer_badge_text',
            'offerBadgeText',
            'offer_title',
            'offerTitle',
            'offer_subtitle',
            'offerSubtitle',
            'offer_banner_image',
            'offerBannerImage',
            'is_offer_card_active',
            'isOfferCardActive',
            'celebration_mode',
            'celebrationMode',
            'celebration_theme',
            'celebrationTheme',
        ]

    # Backend data -> Frontend React format
    def to_representation(self, instance):
        data = super().to_representation(instance)

        data['workingHours'] = {
            'weekdays': (
                instance.working_hours_mon_sat
                if instance.working_hours_mon_sat
                else ""
            ),
            'sunday': (
                instance.working_hours_sunday
                if instance.working_hours_sunday
                else ""
            )
        }

        data['socials'] = {
            'instagram': (
                instance.instagram_url
                if instance.instagram_url
                else ""
            ),
            'facebook': (
                instance.facebook_url
                if instance.facebook_url
                else ""
            ),
            'twitter': (
                instance.twitter_url
                if instance.twitter_url
                else ""
            ),
            'whatsapp': (
                instance.whatsapp_url
                if instance.whatsapp_url
                else ""
            )
        }

        base_ch = float(instance.base_delivery_charge or 0.0)
        base_dist = float(instance.base_delivery_distance or 1.0)
        per_km = float(instance.per_km_charge or 0.0)
        free_thresh = float(instance.free_delivery_threshold) if instance.free_delivery_threshold is not None else None
        radius_val = float(instance.delivery_radius or 0.0)
        is_open_val = bool(instance.is_open)
        is_manual_val = bool(instance.is_manually_open)
        is_paused_val = bool(instance.is_temporarily_paused)
        is_cod_val = bool(instance.is_cod_enabled)
        op_time = str(instance.opening_time) if instance.opening_time else None
        cl_time = str(instance.closing_time) if instance.closing_time else None

        # Expose both formats simultaneously for 100% frontend compatibility
        data['base_delivery_charge'] = base_ch
        data['baseDeliveryCharge'] = base_ch

        data['base_delivery_distance'] = base_dist
        data['baseDeliveryDistance'] = base_dist

        data['per_km_charge'] = per_km
        data['perKmCharge'] = per_km

        data['free_delivery_threshold'] = free_thresh
        data['freeDeliveryThreshold'] = free_thresh

        data['delivery_radius'] = radius_val
        data['deliveryRadius'] = radius_val

        data['is_open'] = is_open_val
        data['isOpen'] = is_open_val

        data['is_manually_open'] = is_manual_val
        data['isManuallyOpen'] = is_manual_val

        data['is_temporarily_paused'] = is_paused_val
        data['isTemporarilyPaused'] = is_paused_val

        data['is_cod_enabled'] = is_cod_val
        data['isCodEnabled'] = is_cod_val

        # Populate active OfferBanners for the home poster carousel
        active_banners = list(OfferBanner.objects.filter(is_active=True).order_by('-created_at'))
        active_banner = active_banners[0] if active_banners else None
        serialized_banners = []
        for b in active_banners:
            b_img = resolve_media_url(self.context.get('request'), b.image) if b.image else None
            b_hidden = bool(
                b.hide_text_overlay
                or not (b.title or b.badge_text or b.subtitle)
            )
            serialized_banners.append({
                'id': b.id,
                'title': str(b.title or ""),
                'subtitle': str(b.subtitle or ""),
                'badgeText': str(b.badge_text or ""),
                'image': b_img,
                'hideTextOverlay': b_hidden,
            })
        data['active_offer_banners'] = serialized_banners
        data['activeOfferBanners'] = serialized_banners
        if active_banner:
            data['offer_badge_text'] = str(active_banner.badge_text or "")
            data['offerBadgeText'] = str(active_banner.badge_text or "")
            data['offer_title'] = str(active_banner.title or "")
            data['offerTitle'] = str(active_banner.title or "")
            data['offer_subtitle'] = str(active_banner.subtitle or "")
            data['offerSubtitle'] = str(active_banner.subtitle or "")
            banner_img = (
                resolve_media_url(self.context.get('request'), active_banner.image)
                if active_banner.image
                else None
            )
            data['offer_banner_image'] = banner_img
            data['offerBannerImage'] = banner_img
            is_hidden = bool(
                active_banner.hide_text_overlay
                or not (active_banner.title or active_banner.badge_text or active_banner.subtitle)
            )
            data['hide_text_overlay'] = is_hidden
            data['hideTextOverlay'] = is_hidden
        else:
            data['offer_badge_text'] = str(instance.offer_badge_text or "Late Night Special")
            data['offerBadgeText'] = str(instance.offer_badge_text or "Late Night Special")
            data['offer_title'] = str(instance.offer_title or "Up to 40% OFF")
            data['offerTitle'] = str(instance.offer_title or "Up to 40% OFF")
            data['offer_subtitle'] = str(instance.offer_subtitle or "Midnight feast on selected items")
            data['offerSubtitle'] = str(instance.offer_subtitle or "Midnight feast on selected items")

            offer_img = (
                resolve_media_url(self.context.get('request'), instance.offer_banner_image)
                if instance.offer_banner_image
                else None
            )
            data['offer_banner_image'] = offer_img
            data['offerBannerImage'] = offer_img
            data['hide_text_overlay'] = False
            data['hideTextOverlay'] = False

        data['is_offer_card_active'] = bool(instance.is_offer_card_active if instance.is_offer_card_active is not None else True)
        data['isOfferCardActive'] = bool(instance.is_offer_card_active if instance.is_offer_card_active is not None else True)

        data['celebration_mode'] = bool(instance.celebration_mode)
        data['celebrationMode'] = bool(instance.celebration_mode)
        data['celebration_theme'] = str(instance.celebration_theme or "christmas")
        data['celebrationTheme'] = str(instance.celebration_theme or "christmas")

        data['opening_time'] = op_time
        data['openingTime'] = op_time

        data['closing_time'] = cl_time
        data['closingTime'] = cl_time

        return data

    # Frontend data -> Backend fields
    def update(self, instance, validated_data):

        working_hours = validated_data.pop('workingHours', None)
        socials = validated_data.pop('socials', None)

        # Handle delivery radius (either camelCase or snake_case)
        if 'delivery_radius' in validated_data:
            instance.delivery_radius = float(validated_data.pop('delivery_radius') or 0.0)
        elif 'deliveryRadius' in validated_data:
            instance.delivery_radius = float(validated_data.pop('deliveryRadius') or 0.0)

        # Handle base delivery charge
        if 'base_delivery_charge' in validated_data:
            instance.base_delivery_charge = validated_data.pop('base_delivery_charge')
        elif 'baseDeliveryCharge' in validated_data:
            instance.base_delivery_charge = validated_data.pop('baseDeliveryCharge')

        # Handle base distance
        if 'base_delivery_distance' in validated_data:
            instance.base_delivery_distance = float(validated_data.pop('base_delivery_distance') or 1.0)
        elif 'baseDeliveryDistance' in validated_data:
            instance.base_delivery_distance = float(validated_data.pop('baseDeliveryDistance') or 1.0)

        # Handle per KM charge
        if 'per_km_charge' in validated_data:
            instance.per_km_charge = validated_data.pop('per_km_charge')
        elif 'perKmCharge' in validated_data:
            instance.per_km_charge = validated_data.pop('perKmCharge')

        # Handle free delivery threshold
        if 'free_delivery_threshold' in validated_data:
            instance.free_delivery_threshold = validated_data.pop('free_delivery_threshold')
        elif 'freeDeliveryThreshold' in validated_data:
            instance.free_delivery_threshold = validated_data.pop('freeDeliveryThreshold')

        # Handle opening & closing times
        if 'opening_time' in validated_data:
            instance.opening_time = validated_data.pop('opening_time')
        elif 'openingTime' in validated_data:
            instance.opening_time = validated_data.pop('openingTime')

        if 'closing_time' in validated_data:
            instance.closing_time = validated_data.pop('closing_time')
        elif 'closingTime' in validated_data:
            instance.closing_time = validated_data.pop('closingTime')

        # Handle manual open
        if 'is_manually_open' in validated_data:
            instance.is_manually_open = validated_data.pop('is_manually_open')
        elif 'isManuallyOpen' in validated_data:
            instance.is_manually_open = validated_data.pop('isManuallyOpen')

        # Handle temporary rush pause
        if 'is_temporarily_paused' in validated_data:
            instance.is_temporarily_paused = validated_data.pop('is_temporarily_paused')
        elif 'isTemporarilyPaused' in validated_data:
            instance.is_temporarily_paused = validated_data.pop('isTemporarilyPaused')

        # Handle COD
        if 'is_cod_enabled' in validated_data:
            instance.is_cod_enabled = validated_data.pop('is_cod_enabled')
        elif 'isCodEnabled' in validated_data:
            instance.is_cod_enabled = validated_data.pop('isCodEnabled')

        # Handle Offer Banner
        if 'offer_badge_text' in validated_data:
            instance.offer_badge_text = validated_data.pop('offer_badge_text')
        elif 'offerBadgeText' in validated_data:
            instance.offer_badge_text = validated_data.pop('offerBadgeText')

        if 'offer_title' in validated_data:
            instance.offer_title = validated_data.pop('offer_title')
        elif 'offerTitle' in validated_data:
            instance.offer_title = validated_data.pop('offerTitle')

        if 'offer_subtitle' in validated_data:
            instance.offer_subtitle = validated_data.pop('offer_subtitle')
        elif 'offerSubtitle' in validated_data:
            instance.offer_subtitle = validated_data.pop('offerSubtitle')

        if 'offer_banner_image' in validated_data:
            instance.offer_banner_image = validated_data.pop('offer_banner_image')
        elif 'offerBannerImage' in validated_data:
            instance.offer_banner_image = validated_data.pop('offerBannerImage')

        if 'is_offer_card_active' in validated_data:
            instance.is_offer_card_active = validated_data.pop('is_offer_card_active')
        elif 'isOfferCardActive' in validated_data:
            instance.is_offer_card_active = validated_data.pop('isOfferCardActive')

        # Handle Celebration Mode
        if 'celebration_mode' in validated_data:
            instance.celebration_mode = validated_data.pop('celebration_mode')
        elif 'celebrationMode' in validated_data:
            instance.celebration_mode = validated_data.pop('celebrationMode')

        if 'celebration_theme' in validated_data:
            instance.celebration_theme = validated_data.pop('celebration_theme')
        elif 'celebrationTheme' in validated_data:
            instance.celebration_theme = validated_data.pop('celebrationTheme')

        # Handle restaurant name / appName
        if 'restaurant_name' in validated_data:
            instance.restaurant_name = validated_data.pop('restaurant_name')
        elif 'appName' in validated_data:
            instance.restaurant_name = validated_data.pop('appName')

        # Handle email
        if 'email_address' in validated_data:
            instance.email_address = validated_data.pop('email_address')
        elif 'email' in validated_data:
            instance.email_address = validated_data.pop('email')

        # Handle phone
        if 'phone_number' in validated_data:
            instance.phone_number = validated_data.pop('phone_number')
        elif 'phone' in validated_data:
            instance.phone_number = validated_data.pop('phone')

        # Handle address
        if 'physical_address' in validated_data:
            instance.physical_address = validated_data.pop('physical_address')
        elif 'address' in validated_data:
            instance.physical_address = validated_data.pop('address')

        # Handle address type
        if 'address_type' in validated_data:
            instance.address_type = validated_data.pop('address_type')
        elif 'type_address' in validated_data:
            instance.address_type = validated_data.pop('type_address')

        # Handle footer description
        if 'footer_description' in validated_data:
            instance.footer_description = validated_data.pop('footer_description')
        elif 'footerDescription' in validated_data:
            instance.footer_description = validated_data.pop('footerDescription')

        # Update any remaining standard fields (e.g. latitude, longitude)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        # Update working hours
        if working_hours:
            instance.working_hours_mon_sat = working_hours.get(
                'weekdays',
                instance.working_hours_mon_sat
            )
            instance.working_hours_sunday = working_hours.get(
                'sunday',
                instance.working_hours_sunday
            )

        # Update social media
        if socials:
            instance.instagram_url = socials.get(
                'instagram',
                instance.instagram_url
            )
            instance.facebook_url = socials.get(
                'facebook',
                instance.facebook_url
            )
            instance.twitter_url = socials.get(
                'twitter',
                instance.twitter_url
            )
            instance.whatsapp_url = socials.get(
                'whatsapp',
                instance.whatsapp_url
            )

        instance.save()

        return instance
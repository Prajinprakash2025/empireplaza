from rest_framework import serializers
from django.db import transaction
from .models import Category, MenuItem, MenuItemVariant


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


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'image']

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        if instance.image:
            ret['image'] = resolve_media_url(self.context.get('request'), instance.image)
        return ret


# ============================================================
# 🌟 VARIANT SERIALIZER (Quantity Removed from Output)
# ============================================================
class MenuItemVariantSerializer(serializers.ModelSerializer):
    class Meta:
        model = MenuItemVariant
        fields = ['id', 'size_name', 'actual_price', 'offer_price', 'packing_charge', 'is_available']

    def to_internal_value(self, data):
        clean_data = dict(data) if not isinstance(data, dict) else data.copy()
        pkg = clean_data.get('packing_charge')
        if pkg in ('', None):
            clean_data['packing_charge'] = 0.00
        return super().to_internal_value(clean_data)


# ============================================================
# 🌟 MAIN MENU ITEM SERIALIZER
# ============================================================
class MenuItemSerializer(serializers.ModelSerializer):
    # This keeps the category name visible in responses
    category_name = serializers.ReadOnlyField(source='category.name') 
    
    # Grabs all related variants and attaches them to the main item
    variants = MenuItemVariantSerializer(many=True, required=False)

    class Meta:
        model = MenuItem
        fields = [
            'id',
            'category',
            'category_name',
            'section',
            'name',
            'description',
            'image',
            'image_position',
            'image_zoom',
            'banner_image',
            'banner_image_position',
            'banner_image_zoom',
            'dietary_preference',
            'has_variants',
            'actual_price',
            'offer_price',
            'packing_charge',
            'is_available',
            'created_at',
            'variants',
        ]

    # 🌟 multipart/form-data വഴി വരുന്ന string-നെ യഥാർത്ഥ list ആക്കി മാറ്റുന്നു
    def to_internal_value(self, data):
        import json
        if hasattr(data, 'dict'):
            clean_data = data.dict()
        else:
            clean_data = dict(data)

        # 🌟 packing_charge empty string or null ആണെങ്കിൽ 0.00 ആക്കുക
        packing_charge = clean_data.get('packing_charge')
        if packing_charge in ('', None):
            clean_data['packing_charge'] = 0.00

        if 'image_position' in clean_data and not clean_data.get('image_position'):
            clean_data['image_position'] = '50% 50%'

        if 'image_zoom' in clean_data and clean_data.get('image_zoom') in ('', None):
            clean_data['image_zoom'] = 1.0

        if 'banner_image_position' in clean_data and not clean_data.get('banner_image_position'):
            clean_data['banner_image_position'] = '50% 50%'

        if 'banner_image_zoom' in clean_data and clean_data.get('banner_image_zoom') in ('', None):
            clean_data['banner_image_zoom'] = 1.0

        # 🌟 Item-ന് variants ഇല്ലെങ്കിൽ വെറുതെ വരുന്ന dummy variants ലിസ്റ്റ് ക്ലിയർ ചെയ്യുക
        has_variants = clean_data.get('has_variants', getattr(self.instance, 'has_variants', False) if self.instance else False)
        if has_variants in (False, 'false', 'False', 0, '0'):
            clean_data['variants'] = []
        else:
            variants = clean_data.get('variants')
            if isinstance(variants, str):
                try:
                    clean_data['variants'] = json.loads(variants)
                except Exception:
                    clean_data['variants'] = []
            elif not isinstance(variants, list):
                clean_data['variants'] = []

        return super().to_internal_value(clean_data)

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        if instance.image:
            ret['image'] = resolve_media_url(self.context.get('request'), instance.image)
        if instance.banner_image:
            ret['banner_image'] = resolve_media_url(self.context.get('request'), instance.banner_image)
        return ret

    # ============================================================
    # 🛑 CUSTOM VALIDATION FOR PRICES & SECTION LIMITS
    # ============================================================
    def validate(self, data):
        section = data.get('section')
        has_variants = data.get('has_variants', getattr(self.instance, 'has_variants', False))

        # 🌟 1. Price Auto-Clean: If product has variants, clear main item prices automatically
        if has_variants:
            data['actual_price'] = None
            data['offer_price'] = None
        else:
            # If no variants, price must be provided for the main item
            actual_price = data.get('actual_price', getattr(self.instance, 'actual_price', None))
            offer_price = data.get('offer_price', getattr(self.instance, 'offer_price', None))
            if actual_price is None and offer_price is None:
                raise serializers.ValidationError({
                    "actual_price": "Price is required for items without variants."
                })

        # 🌟 2. Section Limits Validation
        SECTION_LIMITS = {
            'BEST SELLER': 12,
            'BANNER': 4,
            'COMBO MENU': 6,
            "TODAY'S SPECIAL": 8,
        }

        if section in SECTION_LIMITS:
            limit = SECTION_LIMITS[section]
            
            is_new_item = self.instance is None
            is_changing_section = not is_new_item and self.instance.section != section

            if is_new_item or is_changing_section:
                current_count = MenuItem.objects.filter(section=section).count()
                
                if current_count >= limit:
                    raise serializers.ValidationError({
                        "section": f"Limit exceeded! You can only add up to {limit} products in the '{section}' section."
                    })
        
        return data

    # ============================================================
    # 🌟 CUSTOM CREATE
    # ============================================================
    @transaction.atomic
    def create(self, validated_data):
        variants_data = validated_data.pop('variants', [])
        menu_item = MenuItem.objects.create(**validated_data)
        
        for variant_data in variants_data:
            MenuItemVariant.objects.create(menu_item=menu_item, **variant_data)
            
        return menu_item

    # ============================================================
    # 🌟 CUSTOM UPDATE
    # ============================================================
    @transaction.atomic
    def update(self, instance, validated_data):
        variants_data = validated_data.pop('variants', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if not instance.has_variants:
            instance.variants.all().delete()
        elif variants_data is not None:
            instance.variants.all().delete()
            for variant_data in variants_data:
                MenuItemVariant.objects.create(menu_item=instance, **variant_data)

        return instance
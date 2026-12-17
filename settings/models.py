from django.core.validators import MaxValueValidator
from django.db import models
from django.utils import timezone


class SiteSetting(models.Model):
    # Contact & Location
    restaurant_name = models.CharField(max_length=255, blank=True, null=True, default="")
    email_address = models.EmailField(blank=True, null=True, default="")
    phone_number = models.CharField(max_length=20, blank=True, null=True, default="")
    physical_address = models.TextField(blank=True, null=True, default="")
    address_type = models.TextField(blank=True, null=True, default="")

    # GPS
    latitude = models.DecimalField(
        max_digits=9, decimal_places=6,
        null=True, blank=True, default=0.0
    )
    longitude = models.DecimalField(
        max_digits=9, decimal_places=6,
        null=True, blank=True, default=0.0
    )

    delivery_radius = models.FloatField(default=0.0, help_text="In KM")

    # Delivery Fee Pricing
    base_delivery_charge = models.DecimalField(
        max_digits=6, decimal_places=2, default=20.00,
        help_text="Base delivery charge in INR"
    )
    base_delivery_distance = models.FloatField(
        default=1.0,
        help_text="Base distance in KM covered by base charge"
    )
    per_km_charge = models.DecimalField(
        max_digits=6, decimal_places=2, default=10.00,
        help_text="Charge per KM after base distance"
    )
    free_delivery_threshold = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True, default=None,
        help_text="Order subtotal for free delivery (null = no free delivery)"
    )

    # Delivery time shown to customers
    prep_time_minutes = models.PositiveSmallIntegerField(
        default=20, validators=[MaxValueValidator(240)],
        help_text="Minutes the kitchen needs to get an order ready"
    )
    minutes_per_km = models.PositiveSmallIntegerField(
        default=4, validators=[MaxValueValidator(60)],
        help_text="Minutes the delivery partner needs per KM"
    )
    extra_delivery_minutes = models.PositiveSmallIntegerField(
        default=5, validators=[MaxValueValidator(120)],
        help_text="Extra minutes for pickup, parking and handover"
    )

    # Footer & Working Hours
    footer_description = models.TextField(blank=True, null=True, default="")
    working_hours_mon_sat = models.CharField(
        max_length=100, blank=True, null=True, default=""
    )
    working_hours_sunday = models.CharField(
        max_length=100, blank=True, null=True, default=""
    )

    # Automated Working Hours
    opening_time = models.TimeField(
        null=True, blank=True, help_text="Format: HH:MM:SS"
    )
    closing_time = models.TimeField(
        null=True, blank=True, help_text="Format: HH:MM:SS"
    )

    # Manual Open / Close
    is_manually_open = models.BooleanField(
        default=True,
        help_text="Turn OFF to manually close the restaurant immediately."
    )
    is_temporarily_paused = models.BooleanField(
        default=False,
        help_text="Turn ON to temporarily pause new online orders during heavy rush."
    )

    # Cash on Delivery Control (Default: False / Disabled)
    is_cod_enabled = models.BooleanField(
        default=False,
        help_text="Allow customers to place Cash on Delivery (COD) orders."
    )

    # Festive Celebration Mode Control
    celebration_mode = models.BooleanField(
        default=False,
        help_text="Enable or disable festive celebration mode (fairy lights, snowfall, festive accents)."
    )
    celebration_theme = models.CharField(
        max_length=50,
        default="christmas",
        choices=[
            ("christmas", "Christmas & New Year"),
            ("onam", "Onam"),
            ("vishu", "Vishu"),
            ("eid", "Eid Mubarak"),
            ("diwali", "Diwali"),
        ],
        help_text="Active festival theme"
    )

    # Homepage Promotional Offer Banner Control
    offer_badge_text = models.CharField(
        max_length=100, blank=True, null=True, default="Late Night Special",
        help_text="e.g. 'Late Night Special' or 'Weekend Deal'"
    )
    offer_title = models.CharField(
        max_length=200, blank=True, null=True, default="Up to 40% OFF",
        help_text="e.g. 'Up to 40% OFF' or 'Flat ₹100 OFF'"
    )
    offer_subtitle = models.CharField(
        max_length=255, blank=True, null=True, default="Midnight feast on selected items",
        help_text="Short description displayed on the offer card"
    )
    offer_banner_image = models.ImageField(
        upload_to='offer_banners/', blank=True, null=True,
        help_text="Custom banner poster image for homepage offer card"
    )
    is_offer_card_active = models.BooleanField(
        default=True,
        help_text="Turn ON or OFF to show or hide the Exclusive Offers card on customer homepage."
    )

    # Social Media
    instagram_url = models.URLField(
        max_length=500, blank=True, null=True, default=""
    )
    facebook_url = models.URLField(
        max_length=500, blank=True, null=True, default=""
    )
    twitter_url = models.URLField(
        max_length=500, blank=True, null=True, default=""
    )
    whatsapp_url = models.URLField(
        max_length=500, blank=True, null=True, default=""
    )

    @property
    def is_open(self):
        if not self.is_manually_open or self.is_temporarily_paused:
            return False

        if self.opening_time is None or self.closing_time is None:
            return True

        current_time = timezone.localtime().time()

        if self.opening_time < self.closing_time:
            return self.opening_time <= current_time <= self.closing_time
        else:
            return current_time >= self.opening_time or current_time <= self.closing_time

    # Singleton - only one settings row
    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        pass

    class Meta:
        verbose_name = "Site Setting"
        verbose_name_plural = "Site Settings"

    def __str__(self):
        return "Website Settings"


class OfferBanner(models.Model):
    title = models.CharField(max_length=200, blank=True, null=True, default="")
    subtitle = models.CharField(max_length=255, blank=True, null=True, default="")
    badge_text = models.CharField(max_length=100, blank=True, null=True, default="")
    image = models.ImageField(upload_to='offer_banners/')
    hide_text_overlay = models.BooleanField(
        default=False,
        help_text="If True, hides HTML text and dark gradient overlay so only the graphic poster image is visible."
    )
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Offer Banner"
        verbose_name_plural = "Offer Banners"

    def __str__(self):
        return f"{self.title} ({'ACTIVE' if self.is_active else 'INACTIVE'})"

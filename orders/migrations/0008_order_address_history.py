from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('orders', '0007_order_razorpay_order_id_order_razorpay_payment_id_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='order',
            name='address_history',
            field=models.JSONField(
                blank=True,
                default=list,
                help_text='Previous delivery addresses, oldest first (customer address changes)',
            ),
        ),
    ]

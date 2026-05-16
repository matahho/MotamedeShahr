from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('questionnaires', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='questionoption',
            name='product_filter',
            field=models.JSONField(
                blank=True,
                default=dict,
                help_text='Product attribute key-value pairs to filter by when this option is selected. E.g. {"connectivity": "wireless"}'
            ),
        ),
    ]

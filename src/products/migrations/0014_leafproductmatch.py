import django.db.models.deletion
import django.utils.timezone
import model_utils.fields
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('products', '0013_productpriceproxy_remove_technicalreview_link_and_more'),
        ('questionnaires', '0006_alter_questionnairenode_id'),
    ]

    operations = [
        migrations.CreateModel(
            name='LeafProductMatch',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                (
                    'created',
                    model_utils.fields.AutoCreatedField(
                        default=django.utils.timezone.now, editable=False, verbose_name='created'
                    ),
                ),
                (
                    'modified',
                    model_utils.fields.AutoLastModifiedField(
                        default=django.utils.timezone.now, editable=False, verbose_name='modified'
                    ),
                ),
                (
                    'priority',
                    models.IntegerField(
                        default=0,
                        help_text='Higher value = listed first in recommendations.',
                    ),
                ),
                (
                    'node',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='product_matches',
                        to='questionnaires.questionnairenode',
                    ),
                ),
                (
                    'option',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='product_matches',
                        to='questionnaires.questionoption',
                    ),
                ),
                (
                    'product',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='leaf_matches',
                        to='products.product',
                    ),
                ),
            ],
            options={
                'ordering': ['-priority', 'id'],
                'unique_together': {('node', 'option', 'product')},
            },
        ),
    ]

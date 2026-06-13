"""Drop QuestionOption.product_filter — the JSON-based recommendation filter
is replaced by explicit per-leaf, per-option `LeafProductMatch` rows under
the products app.
"""

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('questionnaires', '0006_alter_questionnairenode_id'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='questionoption',
            name='product_filter',
        ),
    ]

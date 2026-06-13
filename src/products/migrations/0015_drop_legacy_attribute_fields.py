"""Drop the legacy JSON-attribute filtering fields.

Recommendations now flow through `products.LeafProductMatch` rows attached to
leaf nodes of the questionnaire tree (see migration 0014). Any existing
`Category.required_attributes` or `Product.attributes` data is discarded; the
new canvas under each questionnaire's admin is used to recreate matches.
"""

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('products', '0014_leafproductmatch'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='category',
            name='required_attributes',
        ),
        migrations.RemoveField(
            model_name='product',
            name='attributes',
        ),
    ]

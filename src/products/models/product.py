from django.core.exceptions import ValidationError
from django.db import models
import uuid

from model_utils.models import TimeStampedModel


class ProductAttractiveness(models.TextChoices):
    RED = 'red'
    GREEN = 'green'
    YELLOW = 'yellow'


class Product(TimeStampedModel):
    uuid = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
    )
    title = models.CharField(max_length=500)
    category = models.ForeignKey('products.Category', on_delete=models.PROTECT, related_name='products')
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    tags = models.JSONField(
        default=list,
        blank=True,
        null=True,
        help_text='Display tags shown on product cards, e.g. ["Wireless", "Premium"]',
    )

    attributes = models.JSONField(
        default=dict,
        blank=True,
        null=True,
        help_text='Filterable technical attributes, e.g. {"connectivity": "wireless"}',
    )
    is_available = models.BooleanField(default=True)
    attractiveness = models.CharField(
        choices=ProductAttractiveness.choices,
        null=True,
        blank=True,
    )
    technical_rate = models.IntegerField(
        choices=[(i, i) for i in range(1, 6)],
        null=True,
        blank=True,
    )

    def clean(self):
        for attr in self.category.required_attributes:
            if attr not in self.attributes:
                raise ValidationError(f"'{attr}' is required for {self.category.name}")

    @property
    def primary_image(self):
        images = getattr(self, '_prefetched_images', None)
        if images is None:
            images = list(self.images.order_by('order'))
        if not images:
            return None
        return next((img for img in images if img.is_primary), images[0])

    def __str__(self):
        return self.title

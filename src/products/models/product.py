from django.core.exceptions import ValidationError
from django.db import models
import uuid

from model_utils.models import TimeStampedModel


class RecommendationTag(models.TextChoices):
    OUR_CHOICE = 'our_choice', 'Our Choice'
    REVIEWS_ARE_OK = 'reviews_are_ok', 'Reviews are Ok'
    CHEAPEST_PRICE = 'cheapest_price', 'Cheapest Price'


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
    fire_price_buy = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Buy if price drops below this value (shown as green line on chart)',
    )
    fire_price_avoid = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Avoid buying if price is above this value (shown as red line on chart)',
    )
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
    recommendation_tag = models.CharField(
        max_length=20,
        choices=RecommendationTag.choices,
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

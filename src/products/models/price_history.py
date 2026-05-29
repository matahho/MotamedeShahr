from django.db import models
from model_utils.models import TimeStampedModel


class PriceHistory(TimeStampedModel):
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='price_history')
    price = models.DecimalField(max_digits=10, decimal_places=2)
    recorded_at = models.DateField()

    class Meta:
        ordering = ['recorded_at']

    def __str__(self):
        return f'{self.product} — {self.price} @ {self.recorded_at:%Y-%m-%d}'

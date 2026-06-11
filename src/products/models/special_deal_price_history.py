from django.db import models
from model_utils.models import TimeStampedModel


class SpecialDealPriceHistory(TimeStampedModel):
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='special_deals')
    name = models.CharField(max_length=200)
    url = models.URLField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    deal_date = models.DateField()

    class Meta:
        ordering = ['deal_date']

    def __str__(self):
        return f'{self.name} — {self.product} @ {self.deal_date:%Y-%m-%d}'

from django.db import models
from model_utils.models import TimeStampedModel

RATING_CHOICES = [(i, i) for i in range(1, 6)]


class TechnicalReview(TimeStampedModel):
    product = models.OneToOneField('products.Product', on_delete=models.CASCADE, related_name='technical_review')
    description = models.TextField()
    link = models.URLField(blank=True)
    rate = models.IntegerField(choices=RATING_CHOICES)

    def __str__(self):
        return f'Technical review for {self.product} ({self.rate}★)'

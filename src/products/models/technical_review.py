from django.db import models
from model_utils.models import TimeStampedModel

RATING_CHOICES = [(i, i) for i in range(1, 6)]


class TechnicalReview(TimeStampedModel):
    product = models.OneToOneField('products.Product', on_delete=models.CASCADE, related_name='technical_review')
    description = models.TextField()
    rate = models.IntegerField(choices=RATING_CHOICES)

    def __str__(self):
        return f'Technical review for {self.product} ({self.rate}★)'


class TechnicalReviewReference(models.Model):
    technical_review = models.ForeignKey(
        'products.TechnicalReview', on_delete=models.CASCADE, related_name='references'
    )
    name = models.CharField(max_length=200)
    url = models.URLField()

    def __str__(self):
        return self.name

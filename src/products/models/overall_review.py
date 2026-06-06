from django.db import models
from model_utils.models import TimeStampedModel


class OverallReview(TimeStampedModel):
    product = models.OneToOneField('products.Product', on_delete=models.CASCADE, related_name='overall_review')
    summary = models.TextField()

    def __str__(self):
        return f'Overall review for {self.product}'

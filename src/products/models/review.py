from django.conf import settings
from django.db import models
from model_utils.models import TimeStampedModel

RATING_CHOICES = [(i, i) for i in range(1, 6)]


class ReviewStatus(models.TextChoices):
    PENDING = 'pending', 'Pending'
    APPROVED = 'approved', 'Approved'
    DISAPPROVED = 'disapproved', 'Disapproved'


class Review(TimeStampedModel):
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(choices=RATING_CHOICES)
    description = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=ReviewStatus.choices,
        default=ReviewStatus.PENDING,
    )

    tags = models.ManyToManyField('products.ReviewCategory', blank=True, related_name='reviews')

    class Meta:
        unique_together = ('product', 'user')
        ordering = ['-created']

    def __str__(self):
        return f'{self.user} → {self.product} ({self.rating}★)'

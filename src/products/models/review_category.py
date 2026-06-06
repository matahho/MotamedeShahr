from django.db import models


class Sentiment(models.TextChoices):
    POSITIVE = 'positive', 'Positive'
    NEGATIVE = 'negative', 'Negative'
    NEUTRAL = 'neutral', 'Neutral'


class ReviewCategory(models.Model):
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='review_categories')
    name = models.CharField(max_length=100)
    sentiment = models.CharField(max_length=10, choices=Sentiment.choices, default=Sentiment.POSITIVE)
    link = models.URLField(blank=True)

    class Meta:
        ordering = ['-sentiment', 'name']
        unique_together = ('product', 'name')

    def __str__(self):
        return f'{self.name} ({self.product})'

    @property
    def mention_count(self):
        return self.reviews.count()

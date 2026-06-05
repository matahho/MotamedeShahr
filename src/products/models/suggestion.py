from django.db import models
from model_utils.models import TimeStampedModel


class SuggestionType(models.TextChoices):
    GREEN = 'green', 'Green (Buy Today)'
    RED = 'red', 'Red (Avoid)'


class ProductSuggestion(TimeStampedModel):
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='suggestions')
    suggestion_type = models.CharField(max_length=10, choices=SuggestionType.choices)
    notes = models.TextField(blank=True, help_text='Internal notes visible only to admins')

    class Meta:
        unique_together = ('product', 'suggestion_type')
        verbose_name = 'Product Suggestion'
        verbose_name_plural = 'Product Suggestions'

    def __str__(self):
        return f'{self.get_suggestion_type_display()} — {self.product.title}'

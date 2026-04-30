from django.db import models
from model_utils.models import TimeStampedModel


class Questionnaire(TimeStampedModel):

    name = models.CharField(max_length=200)
    category = models.ForeignKey('products.Category', on_delete=models.CASCADE,
                                  null=True, blank=True, related_name='questionnaires')
    version = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.name} v{self.version}"

    
from django.db import models
from model_utils.models import TimeStampedModel


class Questionnaire(TimeStampedModel):
    name = models.CharField(max_length=200)
    category = models.ForeignKey('products.Category', on_delete=models.CASCADE, related_name='questionnaires')

    def get_root_node(self):
        return self.nodes.filter(parent__isnull=True).order_by('id').first()

    def __str__(self):
        return self.name

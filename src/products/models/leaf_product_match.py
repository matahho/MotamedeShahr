from django.core.exceptions import ValidationError
from django.db import models
from model_utils.models import TimeStampedModel


class LeafProductMatch(TimeStampedModel):

    node = models.ForeignKey(
        'questionnaires.QuestionnaireNode',
        on_delete=models.CASCADE,
        related_name='product_matches',
    )
    option = models.ForeignKey(
        'questionnaires.QuestionOption',
        on_delete=models.CASCADE,
        related_name='product_matches',
    )
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.CASCADE,
        related_name='leaf_matches',
    )
    priority = models.IntegerField(
        default=0,
        help_text='Higher value = listed first in recommendations.',
    )

    class Meta:
        unique_together = [('node', 'option', 'product')]
        ordering = ['-priority', 'id']

    def clean(self):
        if self.node.children.exists():
            raise ValidationError({'node': 'Only leaf nodes can have product matches.'})
        if self.option.question_id != self.node.question_id:
            raise ValidationError({'option': "Option must belong to the leaf node's question."})
        if self.product.category_id != self.node.questionnaire.category_id:
            raise ValidationError({'product': "Product must belong to the questionnaire's category."})

    def __str__(self):
        return f'{self.product} @ node {self.node_id} / option {self.option_id}'

from django.db import models


class QuestionnaireNode(models.Model):
    """A position in the questionnaire tree.

    A `Question` is a reusable library entity — the same question can be
    instantiated at multiple distinct nodes (each on a different path).
    """

    questionnaire = models.ForeignKey(
        'questionnaires.Questionnaire',
        on_delete=models.CASCADE,
        related_name='nodes',
    )
    question = models.ForeignKey(
        'questionnaires.Question',
        on_delete=models.CASCADE,
        related_name='node_instances',
    )
    parent = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='children',
        help_text='null = root node of the questionnaire.',
    )
    required_options = models.ManyToManyField(
        'questionnaires.QuestionOption',
        related_name='node_edges',
        blank=True,
        help_text="Options of the PARENT's question that must all be selected to reach this node.",
    )
    priority = models.IntegerField(
        default=0,
        help_text='Higher value = chosen first when multiple sibling nodes match.',
    )

    class Meta:
        ordering = ['-priority']

    def __str__(self):
        return f'Node({self.question}) @ {self.questionnaire}'

from django.db import models
from model_utils.models import TimeStampedModel


class Answer(TimeStampedModel):
    session = models.ForeignKey(
        'questionnaires.QuestionnaireSession',
        on_delete=models.CASCADE,
        related_name='answers'
    )
    question = models.ForeignKey(
        'questionnaires.Question',
        on_delete=models.CASCADE
    )
    selected_options = models.ManyToManyField(
        'questionnaires.QuestionOption',
        related_name='+',
        blank=True
    )

    class Meta:
        unique_together = ['session', 'question']



    def __str__(self):
        return f"Answer to '{self.question.text[:50]}'"

from django.db import models
from model_utils.models import TimeStampedModel

class QuestionType(models.TextChoices):
        single_choice = ('single_choice', 'Single Choice')
        multiple_choices = ('multiple_choice', 'Multiple Choice')

class Question(TimeStampedModel):
    text = models.CharField(max_length=1023)
    questionnaire = models.ForeignKey(
        'questionnaires.Questionnaire',
        on_delete=models.CASCADE,
        related_name='questions'
    )
    question_type = models.CharField(
        max_length=200,
        choices=QuestionType.choices,
    )
    order = models.PositiveIntegerField(default=0)
    is_required = models.BooleanField(default=True)

    def __str__(self):
        return f"Q{self.order}: {self.text[:60]}"


class QuestionOption(models.Model):
    question = models.ForeignKey(
        'questionnaires.Question',
        on_delete=models.CASCADE,
        related_name='options'
    )
    value = models.CharField(max_length=100)
    order = models.PositiveIntegerField(default=0)
    product_filter = models.JSONField(
        default=dict,
        blank=True,
        help_text="Product attribute key-value pairs to filter by when this option is selected. E.g. {\"connectivity\": \"wireless\"}"
    )

    def __str__(self):
        return self.value






from django.db import models
from model_utils.models import TimeStampedModel

class ProductQuestionnaire(TimeStampedModel):
    questions = models.ManyToManyField(
        "questionnaires.Question",
    )


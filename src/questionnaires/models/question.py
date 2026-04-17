from django.db import models
from model_utils.models import TimeStampedModel
import uuid

class Question(TimeStampedModel):
    uuid = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
    )

    text = models.TextField()
    choices = models.ManyToManyField(
        "questionnaires.Choice",
        null=True,
        blank=True,
    )

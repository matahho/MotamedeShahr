from django.db import models
from model_utils.models import TimeStampedModel


class Choice(TimeStampedModel):
    text = models.TextField()

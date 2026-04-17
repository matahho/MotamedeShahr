from django.db import models
import uuid

from model_utils.models import TimeStampedModel


class Product(TimeStampedModel):
    uuid = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True,
    )

    category = models.CharField(
        max_length=255,
        null=True,
        blank=True,
    )

    name = models.CharField(
        max_length=255,
    )

    description = models.TextField()


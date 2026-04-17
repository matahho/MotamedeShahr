from django.db import models
from model_utils.models import TimeStampedModel


class SearchHistory(TimeStampedModel):


    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='search_history',
    )

    search_phrase = models.CharField(
        max_length=255,
        blank=True,
        null=True,
    )

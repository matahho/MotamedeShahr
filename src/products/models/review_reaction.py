from django.conf import settings
from django.db import models
from model_utils.models import TimeStampedModel


class ReactionType(models.TextChoices):
    LIKE = 'like', 'Like'
    DISLIKE = 'dislike', 'Dislike'


class ReviewReaction(TimeStampedModel):
    review = models.ForeignKey('products.Review', on_delete=models.CASCADE, related_name='reactions')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='review_reactions')
    reaction_type = models.CharField(max_length=10, choices=ReactionType.choices)

    class Meta:
        unique_together = ('review', 'user', 'reaction_type')

    def __str__(self):
        return f'{self.user} {self.reaction_type}d review #{self.review_id}'

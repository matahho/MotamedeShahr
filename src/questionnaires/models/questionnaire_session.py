from django.db import models
import uuid


class QuestionnaireSessionStatus(models.TextChoices):
    ABANDONED = ('Abandoned', 'Abandoned')
    IN_PROGRESS = ('In Progress', 'In Progress')
    COMPLETED = ('Completed', 'Completed')


class QuestionnaireSession(models.Model):
    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='questionnaire_sessions',
        null=True,
        blank=True,
    )
    questionnaire = models.ForeignKey('questionnaires.Questionnaire', on_delete=models.CASCADE)
    uuid = models.UUIDField(unique=True, db_index=True, default=uuid.uuid4, editable=False)
    status = models.CharField(
        max_length=31,
        choices=QuestionnaireSessionStatus.choices,
    )
    current_node = models.ForeignKey(
        'questionnaires.QuestionnaireNode',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='active_sessions',
    )
    node_history = models.JSONField(
        default=list,
        help_text='Ordered list of QuestionnaireNode IDs already answered, used for Back navigation.',
    )
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'Session {self.uuid} - {self.status}'

from django.db import models


class QuestionBranch(models.Model):
    question = models.ForeignKey(
        'questionnaires.Question',
        on_delete=models.CASCADE,
        related_name='branches',
    )
    required_options = models.ManyToManyField(
        'questionnaires.QuestionOption',
        related_name='branches',
        help_text='ALL of these options must be selected to trigger this branch.',
    )
    next_question = models.ForeignKey(
        'questionnaires.Question',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='branch_entries',
        help_text='Leave blank to mark this as a leaf (end of path).',
    )
    priority = models.IntegerField(
        default=0,
        help_text='Higher value = checked first when multiple branches match.',
    )

    class Meta:
        ordering = ['-priority']

    def __str__(self):
        return f'Branch for {self.question} (priority {self.priority})'

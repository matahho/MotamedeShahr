from django.db import models
from model_utils.models import TimeStampedModel


class Questionnaire(TimeStampedModel):

    name = models.CharField(max_length=200)
    category = models.ForeignKey('products.Category', on_delete=models.CASCADE, related_name='questionnaires')

    def get_root_question(self):
        from questionnaires.models.question_branch import QuestionBranch

        all_ids = set(self.questions.values_list('id', flat=True))
        pointed_to = set(
            QuestionBranch.objects.filter(next_question_id__in=all_ids).values_list('next_question_id', flat=True)
        )
        return self.questions.filter(id__in=all_ids - pointed_to).order_by('id').first()

    def __str__(self):
        return self.name

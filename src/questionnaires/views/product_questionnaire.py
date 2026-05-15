from django.shortcuts import get_object_or_404, render
from django.views import View

from questionnaires.models import QuestionnaireSession, QuestionnaireSessionStatus, Question


class ProductQuestionnaireView(View):

    def get(self, request, questionnaire_session_uuid):
        session = get_object_or_404(
            QuestionnaireSession,
            uuid=questionnaire_session_uuid,
            status=QuestionnaireSessionStatus.IN_PROGRESS
        )
        questions = self._get_all_related_questions(session)
        context = {
            'session': session,
            'questions': questions,
        }
        print(questions)
        #TODO

    def _get_all_related_questions(self, questionnaire_session:QuestionnaireSession):
        questionnaire_id = questionnaire_session.questionnaire_id

        return Question.objects.filter(
            questionnaire_id=questionnaire_id,
        ).order_by('order', 'created')


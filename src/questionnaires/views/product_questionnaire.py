import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.views import View

from questionnaires.models import (
    Answer,
    Question,
    QuestionnaireSession,
    QuestionnaireSessionStatus,
)


class ProductQuestionnaireView(View):

    def get(self, request, questionnaire_session_uuid):
        session = get_object_or_404(
            QuestionnaireSession,
            uuid=questionnaire_session_uuid,
            status=QuestionnaireSessionStatus.IN_PROGRESS
        )
        questions = (
            Question.objects
            .filter(questionnaire_id=session.questionnaire_id)
            .prefetch_related('options')
            .order_by('order', 'created')
        )

        existing_answers = {}
        # TODO : It must be deleted !
        for answer in session.answers.prefetch_related('selected_options').all():
            existing_answers[answer.question_id] = list(
                answer.selected_options.values_list('id', flat=True)
            )

        category = session.questionnaire.category
        context = {
            'session': session,
            'questions': questions,
            'questions_count': questions.count(),
            'existing_answers': existing_answers,
            'category': category,
        }
        return render(request, 'shop/questionnaire.html', context)

    def post(self, request, questionnaire_session_uuid):
        session = get_object_or_404(
            QuestionnaireSession,
            uuid=questionnaire_session_uuid,
            status=QuestionnaireSessionStatus.IN_PROGRESS
        )

        try:
            data = json.loads(request.body)
        except (json.JSONDecodeError, ValueError):
            return JsonResponse({'status': 'error', 'error': 'Invalid JSON'}, status=400)

        answers_data = data.get('answers', [])
        questionnaire_question_ids = set(
            session.questionnaire.questions.values_list('id', flat=True)
        )

        for item in answers_data:
            question_id = item.get('question_id')
            option_ids = item.get('option_ids', [])

            if not question_id or question_id not in questionnaire_question_ids:
                continue

            answer, _ = Answer.objects.get_or_create(
                session=session,
                question_id=question_id
            )
            answer.selected_options.set(option_ids)

        session.status = QuestionnaireSessionStatus.COMPLETED
        session.completed_at = timezone.now()
        session.save()

        redirect_url = reverse(
            'products:session-results',
            kwargs={'questionnaire_session_uuid': str(session.uuid)}
        )
        return JsonResponse({'status': 'ok', 'redirect_url': redirect_url})

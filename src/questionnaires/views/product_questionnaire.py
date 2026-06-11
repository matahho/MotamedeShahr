import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views import View

from questionnaires.models import (
    Answer,
    Question,
    QuestionnaireSession,
    QuestionnaireSessionStatus,
)
from questionnaires.models.question_branch import QuestionBranch


def _resolve_next_question(question, selected_option_ids):
    """Both single- and multi-choice resolve through QuestionBranch.

    Find the branch whose `required_options` is the largest subset of the user's
    selection. Ties broken by `priority` (highest first).
    """
    selected = set(selected_option_ids)
    if not selected:
        return None
    best_branch = None
    best_size = -1
    best_priority = float('-inf')
    branches = (
        QuestionBranch.objects.filter(question=question).prefetch_related('required_options').order_by('-priority')
    )
    for branch in branches:
        required = set(branch.required_options.values_list('id', flat=True))
        if not required or not required.issubset(selected):
            continue
        size = len(required)
        if size > best_size or (size == best_size and branch.priority > best_priority):
            best_size = size
            best_priority = branch.priority
            best_branch = branch
    return best_branch.next_question if best_branch else None


class ProductQuestionnaireView(View):

    def _get_or_init_current_question(self, session):
        if session.current_question_id:
            return session.current_question
        root = session.questionnaire.get_root_question()
        if root:
            session.current_question = root
            session.save(update_fields=['current_question'])
        return root

    def get(self, request, questionnaire_session_uuid):
        session = get_object_or_404(
            QuestionnaireSession.objects.select_related('questionnaire__category', 'current_question'),
            uuid=questionnaire_session_uuid,
            status=QuestionnaireSessionStatus.IN_PROGRESS,
        )

        # Back navigation
        if request.GET.get('back') and session.question_history:
            prev_question_id = session.question_history[-1]
            session.question_history = session.question_history[:-1]
            # Remove the answer for the question we're going back TO so user re-answers it
            Answer.objects.filter(session=session, question_id=prev_question_id).delete()
            session.current_question_id = prev_question_id
            session.save(update_fields=['current_question', 'question_history'])
            return redirect(
                reverse(
                    'questionnaires:product-questionnaires', kwargs={'questionnaire_session_uuid': str(session.uuid)}
                )
            )

        question = self._get_or_init_current_question(session)
        if not question:
            return redirect(
                reverse('products:session-results', kwargs={'questionnaire_session_uuid': str(session.uuid)})
            )

        # Pre-load existing answer (for back-navigation display)
        existing_answer = (
            Answer.objects.filter(session=session, question=question).prefetch_related('selected_options').first()
        )
        existing_option_ids = (
            set(existing_answer.selected_options.values_list('id', flat=True)) if existing_answer else set()
        )

        options = list(question.options.order_by('id'))
        step_number = len(session.question_history) + 1

        context = {
            'session': session,
            'question': question,
            'options': options,
            'existing_option_ids': existing_option_ids,
            'step_number': step_number,
            'has_history': bool(session.question_history),
            'category': session.questionnaire.category,
        }
        return render(request, 'shop/questionnaire.html', context)

    def post(self, request, questionnaire_session_uuid):
        session = get_object_or_404(
            QuestionnaireSession.objects.select_related('questionnaire', 'current_question'),
            uuid=questionnaire_session_uuid,
            status=QuestionnaireSessionStatus.IN_PROGRESS,
        )

        try:
            data = json.loads(request.body)
        except (json.JSONDecodeError, ValueError):
            return JsonResponse({'status': 'error', 'error': 'Invalid JSON'}, status=400)

        question_id = data.get('question_id')
        option_ids = data.get('option_ids', [])

        # Validate
        if not session.questionnaire.questions.filter(id=question_id).exists():
            return JsonResponse({'status': 'error', 'error': 'Invalid question'}, status=400)

        question = Question.objects.get(id=question_id)

        # Save answer
        answer, _ = Answer.objects.get_or_create(session=session, question=question)
        answer.selected_options.set(option_ids)

        # Advance history
        history = session.question_history or []
        history.append(question_id)

        # Resolve next question
        next_q = _resolve_next_question(question, option_ids)

        if next_q is None:
            session.status = QuestionnaireSessionStatus.COMPLETED
            session.completed_at = timezone.now()
            session.question_history = history
            session.save(update_fields=['status', 'completed_at', 'question_history'])
            redirect_url = reverse(
                'products:session-results',
                kwargs={'questionnaire_session_uuid': str(session.uuid)},
            )
            return JsonResponse({'status': 'ok', 'redirect_url': redirect_url})

        session.current_question = next_q
        session.question_history = history
        session.save(update_fields=['current_question', 'question_history'])

        next_url = reverse(
            'questionnaires:product-questionnaires',
            kwargs={'questionnaire_session_uuid': str(session.uuid)},
        )
        return JsonResponse({'status': 'ok', 'redirect_url': next_url})

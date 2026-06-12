import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views import View

from questionnaires.models import (
    Answer,
    QuestionnaireNode,
    QuestionnaireSession,
    QuestionnaireSessionStatus,
)


def _resolve_next_node(current_node, selected_option_ids):
    """Pick the child node whose required_options is the largest subset of the
    user's selection. Ties broken by priority (highest first)."""
    selected = set(selected_option_ids)
    if not selected:
        return None
    best = None
    best_size = -1
    best_priority = float('-inf')
    for child in current_node.children.prefetch_related('required_options'):
        required = set(child.required_options.values_list('id', flat=True))
        if not required or not required.issubset(selected):
            continue
        size = len(required)
        if size > best_size or (size == best_size and child.priority > best_priority):
            best, best_size, best_priority = child, size, child.priority
    return best


class ProductQuestionnaireView(View):

    def _get_or_init_current_node(self, session):
        if session.current_node_id:
            return session.current_node
        root = session.questionnaire.get_root_node()
        if root:
            session.current_node = root
            session.save(update_fields=['current_node'])
        return root

    def get(self, request, questionnaire_session_uuid):
        session = get_object_or_404(
            QuestionnaireSession.objects.select_related('questionnaire__category', 'current_node__question'),
            uuid=questionnaire_session_uuid,
            status=QuestionnaireSessionStatus.IN_PROGRESS,
        )

        # Back navigation: pop last node off node_history
        if request.GET.get('back') and session.node_history:
            prev_node_id = session.node_history[-1]
            session.node_history = session.node_history[:-1]
            prev_node = QuestionnaireNode.objects.filter(id=prev_node_id).first()
            if prev_node:
                Answer.objects.filter(session=session, question_id=prev_node.question_id).delete()
                session.current_node = prev_node
            session.save(update_fields=['current_node', 'node_history'])
            return redirect(
                reverse(
                    'questionnaires:product-questionnaires',
                    kwargs={'questionnaire_session_uuid': str(session.uuid)},
                )
            )

        node = self._get_or_init_current_node(session)
        if not node:
            return redirect(
                reverse('products:session-results', kwargs={'questionnaire_session_uuid': str(session.uuid)})
            )

        question = node.question
        # Pre-load existing answer (for back-navigation display)
        existing_answer = (
            Answer.objects.filter(session=session, question=question).prefetch_related('selected_options').first()
        )
        existing_option_ids = (
            set(existing_answer.selected_options.values_list('id', flat=True)) if existing_answer else set()
        )

        options = list(question.options.order_by('id'))
        step_number = len(session.node_history) + 1

        context = {
            'session': session,
            'question': question,
            'options': options,
            'existing_option_ids': existing_option_ids,
            'step_number': step_number,
            'has_history': bool(session.node_history),
            'category': session.questionnaire.category,
        }
        return render(request, 'shop/questionnaire.html', context)

    def post(self, request, questionnaire_session_uuid):
        session = get_object_or_404(
            QuestionnaireSession.objects.select_related('questionnaire', 'current_node__question'),
            uuid=questionnaire_session_uuid,
            status=QuestionnaireSessionStatus.IN_PROGRESS,
        )

        try:
            data = json.loads(request.body)
        except (json.JSONDecodeError, ValueError):
            return JsonResponse({'status': 'error', 'error': 'Invalid JSON'}, status=400)

        question_id = data.get('question_id')
        option_ids = data.get('option_ids', [])

        node = session.current_node
        if not node or node.question_id != question_id:
            return JsonResponse({'status': 'error', 'error': 'Invalid question'}, status=400)

        # Save answer
        answer, _ = Answer.objects.get_or_create(session=session, question_id=question_id)
        answer.selected_options.set(option_ids)

        history = list(session.node_history or [])
        history.append(node.id)

        next_node = _resolve_next_node(node, option_ids)

        if next_node is None:
            session.status = QuestionnaireSessionStatus.COMPLETED
            session.completed_at = timezone.now()
            session.node_history = history
            session.save(update_fields=['status', 'completed_at', 'node_history'])
            return JsonResponse(
                {
                    'status': 'ok',
                    'redirect_url': reverse(
                        'products:session-results',
                        kwargs={'questionnaire_session_uuid': str(session.uuid)},
                    ),
                }
            )

        session.current_node = next_node
        session.node_history = history
        session.save(update_fields=['current_node', 'node_history'])

        return JsonResponse(
            {
                'status': 'ok',
                'redirect_url': reverse(
                    'questionnaires:product-questionnaires',
                    kwargs={'questionnaire_session_uuid': str(session.uuid)},
                ),
            }
        )

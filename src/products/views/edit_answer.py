import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string
from django.views import View

from products.utils import answered_node_ids, get_session_products
from questionnaires.models import (
    Answer,
    QuestionnaireNode,
    QuestionnaireSession,
    QuestionnaireSessionStatus,
    QuestionType,
)
from questionnaires.views.product_questionnaire import _resolve_next_node


def _locate_edit(path, current_node_id, node_id):
    """Resolve where an edit lands in the flow.

    Returns ``(history_base, downstream_ids, is_editing_existing)`` or ``None``
    if the node is neither an answered node nor the pending current node.
    """
    if node_id in path:
        idx = path.index(node_id)
        return path[: idx + 1], path[idx + 1 :], True
    if node_id == current_node_id:
        return path + [node_id], [], False
    return None


def _clear_downstream_answers(session, history_base, downstream_ids):
    """Delete answers for downstream nodes, protecting questions reused upstream."""
    retained_qids = set(QuestionnaireNode.objects.filter(id__in=history_base).values_list('question_id', flat=True))
    downstream_qids = (
        set(QuestionnaireNode.objects.filter(id__in=downstream_ids).values_list('question_id', flat=True))
        - retained_qids
    )
    if downstream_qids:
        Answer.objects.filter(session=session, question_id__in=downstream_qids).delete()


class EditAnswerView(View):
    """Inline editing of a completed session's answers from the results page.

    Re-selecting an answer at any node truncates the flow at that node, clears
    all downstream answers, and re-derives the next step. The session stays
    COMPLETED throughout so the results page remains reachable.
    """

    def post(self, request, questionnaire_session_uuid):
        session = get_object_or_404(
            QuestionnaireSession.objects.select_related('questionnaire__category', 'current_node__question'),
            uuid=questionnaire_session_uuid,
            status=QuestionnaireSessionStatus.COMPLETED,
        )

        try:
            data = json.loads(request.body)
        except (json.JSONDecodeError, ValueError):
            return JsonResponse({'status': 'error', 'error': 'Invalid JSON'}, status=400)

        node_id = data.get('node_id')
        path = answered_node_ids(session)

        located = _locate_edit(path, session.current_node_id, node_id)
        if located is None:
            return JsonResponse({'status': 'error', 'error': 'Invalid node'}, status=400)
        history_base, downstream_ids, is_editing_existing = located

        node = (
            QuestionnaireNode.objects.select_related('question')
            .prefetch_related('question__options', 'children__required_options')
            .filter(id=node_id)
            .first()
        )
        if node is None:
            return JsonResponse({'status': 'error', 'error': 'Invalid node'}, status=400)

        option_ids = self._clean_option_ids(node, data.get('option_ids', []))
        if not option_ids:
            return JsonResponse({'status': 'error', 'error': 'No valid options'}, status=400)

        existing_answer = Answer.objects.filter(session=session, question_id=node.question_id).first()
        existing_ids = (
            set(existing_answer.selected_options.values_list('id', flat=True)) if existing_answer is not None else set()
        )
        if is_editing_existing and set(option_ids) == existing_ids:
            return JsonResponse(
                {
                    'status': 'ok',
                    'is_noop': True,
                    'removed_node_ids': [],
                    'complete': session.current_node_id in path,
                }
            )

        answer, _ = Answer.objects.get_or_create(session=session, question_id=node.question_id)
        answer.selected_options.set(option_ids)
        _clear_downstream_answers(session, history_base, downstream_ids)

        next_node = _resolve_next_node(node, option_ids)
        if next_node is None:
            return self._complete_response(request, session, node, history_base, downstream_ids)
        return self._next_question_response(request, session, next_node, history_base, downstream_ids)

    @staticmethod
    def _clean_option_ids(node, option_ids):
        valid = set(node.question.options.values_list('id', flat=True))
        cleaned = [oid for oid in option_ids if oid in valid]
        if node.question.question_type == QuestionType.single_choice:
            cleaned = cleaned[:1]
        return cleaned

    def _complete_response(self, request, session, node, history_base, downstream_ids):
        session.current_node = node
        session.node_history = history_base
        session.save(update_fields=['current_node', 'node_history'])

        products, has_filters, _ = get_session_products(session, '')
        products_html = render_to_string(
            'includes/products_grid.html',
            {
                'products': products,
                'category': session.questionnaire.category,
                'session': session,
                'has_filters': has_filters,
                'search_query': '',
            },
            request=request,
        )
        return JsonResponse(
            {
                'status': 'ok',
                'is_noop': False,
                'removed_node_ids': downstream_ids,
                'complete': True,
                'next_node_id': None,
                'next_question_html': None,
                'products_html': products_html,
                'total_count': len(products),
                'has_filters': has_filters,
            }
        )

    def _next_question_response(self, request, session, next_node, history_base, downstream_ids):
        session.current_node = next_node
        session.node_history = history_base
        session.save(update_fields=['current_node', 'node_history'])

        block = {
            'node': next_node,
            'question': next_node.question,
            'options': list(next_node.question.options.order_by('id')),
            'selected_ids': set(),
            'active': True,
        }
        next_question_html = render_to_string(
            'includes/editable_question_block.html',
            {'block': block, 'session': session},
            request=request,
        )
        return JsonResponse(
            {
                'status': 'ok',
                'is_noop': False,
                'removed_node_ids': downstream_ids,
                'complete': False,
                'next_node_id': next_node.id,
                'next_question_html': next_question_html,
                'products_html': None,
                'total_count': None,
            }
        )

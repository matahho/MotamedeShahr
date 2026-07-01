from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie

from products.utils import get_session_products, build_qa_blocks, answered_node_ids
from questionnaires.models import QuestionnaireSession, QuestionnaireSessionStatus


@method_decorator(ensure_csrf_cookie, name='dispatch')
class SessionResultsView(View):

    def get(self, request, questionnaire_session_uuid):
        session = get_object_or_404(
            QuestionnaireSession.objects.select_related('questionnaire__category', 'current_node__question'),
            uuid=questionnaire_session_uuid,
            status=QuestionnaireSessionStatus.COMPLETED,
        )
        category = session.questionnaire.category

        answered = answered_node_ids(session)
        pending_node = (
            session.current_node if (session.current_node_id and session.current_node_id not in answered) else None
        )
        is_complete = pending_node is None

        search_query = request.GET.get('q', '').strip()

        if is_complete:
            products, has_filters, _ = get_session_products(session, search_query)
        else:
            products, has_filters = [], False

        qa_blocks = build_qa_blocks(session, answered)
        if pending_node is not None:
            qa_blocks.append(
                {
                    'node': pending_node,
                    'question': pending_node.question,
                    'options': list(pending_node.question.options.order_by('id')),
                    'selected_ids': set(),
                    'active': True,
                }
            )

        context = {
            'session': session,
            'category': category,
            'products': products,
            'total_count': len(products),
            'qa_blocks': qa_blocks,
            'is_complete': is_complete,
            'pending_node': pending_node,
            'has_filters': has_filters,
            'search_query': search_query,
            'edit_url': reverse(
                'products:edit-answer',
                kwargs={'questionnaire_session_uuid': str(session.uuid)},
            ),
        }
        return render(request, 'shop/product_results.html', context)

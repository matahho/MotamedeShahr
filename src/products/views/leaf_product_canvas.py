import json

from django.core.exceptions import ValidationError
from django.db.models import Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie

from products.models import LeafProductMatch, Product
from questionnaires.models import (
    Questionnaire,
    QuestionnaireNode,
    QuestionOption,
)


@method_decorator(ensure_csrf_cookie, name='get')
class LeafProductCanvasView(View):
    """Admin canvas for matching products to (leaf node, option) pairs.

    Mirrors the structure of the questionnaire tree builder — same GET-renders-page,
    POST-dispatches-on-action pattern — but the tree is read-only here; the only
    edits affect `LeafProductMatch` rows.
    """

    def get(self, request, questionnaire_id):
        questionnaire = get_object_or_404(Questionnaire, pk=questionnaire_id)
        category = questionnaire.category

        products_data = [
            {
                'id': p.id,
                'uuid': str(p.uuid),
                'title': p.title,
                'price': str(p.price),
                'is_available': p.is_available,
            }
            for p in Product.objects.filter(category=category).order_by('title')
        ]

        questions = list(questionnaire.questions.prefetch_related('options').order_by('id'))
        questions_data = [
            {
                'id': q.id,
                'text': q.text,
                'question_type': q.question_type,
                'options': [{'id': o.id, 'text': o.text} for o in q.options.order_by('id')],
            }
            for q in questions
        ]

        nodes = list(
            questionnaire.nodes.annotate(children_count=Count('children'))
            .prefetch_related('required_options')
            .order_by('id')
        )
        nodes_data = [
            {
                'id': n.id,
                'question_id': n.question_id,
                'parent_id': n.parent_id,
                'required_option_ids': [o.id for o in n.required_options.all()],
                'priority': n.priority,
                'is_leaf': n.children_count == 0,
            }
            for n in nodes
        ]

        matches_data = [
            {
                'id': m.id,
                'node_id': m.node_id,
                'option_id': m.option_id,
                'product_id': m.product_id,
                'priority': m.priority,
            }
            for m in LeafProductMatch.objects.filter(node__questionnaire=questionnaire).order_by('-priority', 'id')
        ]

        return render(
            request,
            'admin/leaf_product_canvas.html',
            {
                'questionnaire': questionnaire,
                'category': category,
                'questionnaire_id': questionnaire.id,
                'category_id': category.id,
                'products_json': json.dumps(products_data),
                'questions_json': json.dumps(questions_data),
                'nodes_json': json.dumps(nodes_data),
                'matches_json': json.dumps(matches_data),
            },
        )

    def post(self, request, questionnaire_id):
        questionnaire = get_object_or_404(Questionnaire, pk=questionnaire_id)
        try:
            data = json.loads(request.body)
        except (json.JSONDecodeError, ValueError):
            return JsonResponse({'ok': False, 'error': 'Invalid JSON'}, status=400)

        action = data.get('action')

        if action == 'attach_product':
            return self._attach_product(questionnaire, data)
        if action == 'detach_product':
            return self._detach_product(questionnaire, data)
        if action == 'update_priority':
            return self._update_priority(questionnaire, data)

        return JsonResponse({'ok': False, 'error': 'Unknown action'}, status=400)

    @staticmethod
    def _attach_product(questionnaire, data):
        node = get_object_or_404(QuestionnaireNode, id=data.get('node_id'), questionnaire=questionnaire)
        option = get_object_or_404(QuestionOption, id=data.get('option_id'))
        product = get_object_or_404(Product, id=data.get('product_id'))
        priority = int(data.get('priority', 0) or 0)

        match = LeafProductMatch(node=node, option=option, product=product, priority=priority)
        try:
            match.full_clean()
        except ValidationError as e:
            return JsonResponse({'ok': False, 'error': '; '.join(_flatten_errors(e))}, status=400)

        match, _ = LeafProductMatch.objects.get_or_create(
            node=node,
            option=option,
            product=product,
            defaults={'priority': priority},
        )
        return JsonResponse(
            {
                'ok': True,
                'match': {
                    'id': match.id,
                    'node_id': match.node_id,
                    'option_id': match.option_id,
                    'product_id': match.product_id,
                    'priority': match.priority,
                },
            }
        )

    @staticmethod
    def _detach_product(questionnaire, data):
        match = get_object_or_404(
            LeafProductMatch,
            id=data.get('match_id'),
            node__questionnaire=questionnaire,
        )
        match.delete()
        return JsonResponse({'ok': True})

    @staticmethod
    def _update_priority(questionnaire, data):
        match = get_object_or_404(
            LeafProductMatch,
            id=data.get('match_id'),
            node__questionnaire=questionnaire,
        )
        match.priority = int(data.get('priority', 0) or 0)
        match.save(update_fields=['priority'])
        return JsonResponse({'ok': True, 'priority': match.priority})


def _flatten_errors(error):
    if hasattr(error, 'message_dict'):
        for field, msgs in error.message_dict.items():
            for m in msgs:
                yield f'{field}: {m}'
    else:
        for m in error.messages:
            yield m

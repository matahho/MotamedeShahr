import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie

from questionnaires.models import (
    Question,
    Questionnaire,
    QuestionnaireNode,
    QuestionOption,
)


@method_decorator(ensure_csrf_cookie, name='get')
class QuestionnaireTreeBuilderView(View):

    def get(self, request, questionnaire_id):
        questionnaire = get_object_or_404(Questionnaire, pk=questionnaire_id)

        # Library: all reusable Questions in this questionnaire
        questions = list(questionnaire.questions.prefetch_related('options', 'node_instances').order_by('id'))
        questions_data = [
            {
                'id': q.id,
                'text': q.text,
                'question_type': q.question_type,
                'options': [{'id': o.id, 'text': o.text} for o in q.options.order_by('id')],
                'used_count': q.node_instances.count(),
            }
            for q in questions
        ]

        # Tree: all nodes for this questionnaire
        nodes = list(questionnaire.nodes.prefetch_related('required_options').order_by('id'))
        nodes_data = [
            {
                'id': n.id,
                'question_id': n.question_id,
                'parent_id': n.parent_id,
                'required_option_ids': [o.id for o in n.required_options.all()],
                'priority': n.priority,
            }
            for n in nodes
        ]

        return render(
            request,
            'admin/questionnaire_tree_builder.html',
            {
                'questionnaire': questionnaire,
                'questions_json': json.dumps(questions_data),
                'nodes_json': json.dumps(nodes_data),
            },
        )

    def post(self, request, questionnaire_id):  # NOQA: C901
        questionnaire = get_object_or_404(Questionnaire, pk=questionnaire_id)
        try:
            data = json.loads(request.body)
        except (json.JSONDecodeError, ValueError):
            return JsonResponse({'ok': False, 'error': 'Invalid JSON'}, status=400)

        action = data.get('action')

        if action == 'add_question':
            text = data.get('text', '').strip()
            qtype = data.get('question_type', 'single_choice')
            if not text:
                return JsonResponse({'ok': False, 'error': 'Text required'}, status=400)
            q = Question.objects.create(
                questionnaire=questionnaire,
                text=text,
                question_type=qtype,
            )
            return JsonResponse(
                {
                    'ok': True,
                    'question': {
                        'id': q.id,
                        'text': q.text,
                        'question_type': q.question_type,
                        'options': [],
                        'used_count': 0,
                    },
                }
            )

        if action == 'add_option':
            question = get_object_or_404(
                Question,
                id=data['question_id'],
                questionnaire=questionnaire,
            )
            text = data.get('text', '').strip()
            if not text:
                return JsonResponse({'ok': False, 'error': 'Text required'}, status=400)
            opt = QuestionOption.objects.create(question=question, text=text)
            return JsonResponse({'ok': True, 'option': {'id': opt.id, 'text': opt.text}})

        if action == 'add_node':
            question = get_object_or_404(
                Question,
                id=data['question_id'],
                questionnaire=questionnaire,
            )
            parent_id = data.get('parent_id')
            required_option_ids = data.get('required_option_ids', [])
            priority = int(data.get('priority', 0) or 0)

            parent = None
            if parent_id is not None:
                parent = get_object_or_404(
                    QuestionnaireNode,
                    id=parent_id,
                    questionnaire=questionnaire,
                )
            # parent_id is None → either the root or a floating node (to be wired later).
            # The first parent=null node created is the walk's entry point; others are orphans.

            node = QuestionnaireNode.objects.create(
                questionnaire=questionnaire,
                question=question,
                parent=parent,
                priority=priority,
            )
            if required_option_ids:
                node.required_options.set(required_option_ids)
            return JsonResponse(
                {
                    'ok': True,
                    'node': {
                        'id': node.id,
                        'question_id': node.question_id,
                        'parent_id': node.parent_id,
                        'required_option_ids': list(required_option_ids),
                        'priority': node.priority,
                    },
                }
            )

        if action == 'wire_node':
            node = get_object_or_404(
                QuestionnaireNode,
                id=data['node_id'],
                questionnaire=questionnaire,
            )
            if node.parent_id is not None:
                return JsonResponse(
                    {'ok': False, 'error': 'Node is already wired to a parent'},
                    status=400,
                )
            if node.children.exists():
                return JsonResponse(
                    {'ok': False, 'error': 'Node has its own children — clone instead'},
                    status=400,
                )
            parent = get_object_or_404(
                QuestionnaireNode,
                id=data['parent_id'],
                questionnaire=questionnaire,
            )
            if parent.id == node.id:
                return JsonResponse({'ok': False, 'error': 'Self-parent'}, status=400)
            node.parent = parent
            node.save(update_fields=['parent'])
            required_option_ids = data.get('required_option_ids', [])
            if required_option_ids is not None:
                node.required_options.set(required_option_ids)
            return JsonResponse(
                {
                    'ok': True,
                    'node': {
                        'id': node.id,
                        'question_id': node.question_id,
                        'parent_id': node.parent_id,
                        'required_option_ids': list(node.required_options.values_list('id', flat=True)),
                        'priority': node.priority,
                    },
                }
            )

        if action == 'delete_node':
            node = get_object_or_404(
                QuestionnaireNode,
                id=data['node_id'],
                questionnaire=questionnaire,
            )
            node.delete()
            return JsonResponse({'ok': True})

        if action == 'update_node_priority':
            node = get_object_or_404(
                QuestionnaireNode,
                id=data['node_id'],
                questionnaire=questionnaire,
            )
            node.priority = int(data.get('priority', 0) or 0)
            node.save(update_fields=['priority'])
            return JsonResponse({'ok': True, 'priority': node.priority})

        if action == 'change_node_question':
            node = get_object_or_404(
                QuestionnaireNode,
                id=data['node_id'],
                questionnaire=questionnaire,
            )
            new_question = get_object_or_404(
                Question,
                id=data['question_id'],
                questionnaire=questionnaire,
            )
            node.question = new_question
            node.save(update_fields=['question'])
            return JsonResponse(
                {
                    'ok': True,
                    'node': {
                        'id': node.id,
                        'question_id': node.question_id,
                        'parent_id': node.parent_id,
                        'required_option_ids': list(node.required_options.values_list('id', flat=True)),
                        'priority': node.priority,
                    },
                }
            )

        return JsonResponse({'ok': False, 'error': 'Unknown action'}, status=400)

import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import ensure_csrf_cookie

from questionnaires.models import Questionnaire, Question, QuestionOption
from questionnaires.models.question_branch import QuestionBranch


@method_decorator(ensure_csrf_cookie, name='get')
class QuestionnaireTreeBuilderView(View):

    def get(self, request, questionnaire_id):
        questionnaire = get_object_or_404(Questionnaire, pk=questionnaire_id)
        questions = list(
            questionnaire.questions.prefetch_related(
                'options',
                'branches__required_options',
                'branches__next_question',
            ).order_by('id')
        )
        questions_data = [
            {
                'id': q.id,
                'text': q.text,
                'question_type': q.question_type,
                'options': [{'id': opt.id, 'text': opt.text} for opt in sorted(q.options.all(), key=lambda o: o.id)],
                'branches': [
                    {
                        'id': b.id,
                        'required_option_ids': [o.id for o in b.required_options.all()],
                        'next_question_id': b.next_question_id,
                        'priority': b.priority,
                    }
                    for b in q.branches.all()
                ],
            }
            for q in questions
        ]
        return render(
            request,
            'admin/questionnaire_tree_builder.html',
            {
                'questionnaire': questionnaire,
                'questions_json': json.dumps(questions_data),
            },
        )

    def post(self, request, questionnaire_id):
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
                        'branches': [],
                    },
                }
            )

        if action == 'add_option':
            question = get_object_or_404(Question, id=data['question_id'], questionnaire=questionnaire)
            text = data.get('text', '').strip()
            if not text:
                return JsonResponse({'ok': False, 'error': 'Text required'}, status=400)
            opt = QuestionOption.objects.create(question=question, text=text)
            return JsonResponse(
                {
                    'ok': True,
                    'option': {'id': opt.id, 'text': opt.text},
                }
            )

        if action == 'create_branch':
            question = get_object_or_404(Question, id=data['question_id'], questionnaire=questionnaire)
            option_ids = data.get('option_ids', [])
            next_q_id = data.get('next_question_id')
            priority = int(data.get('priority', 0) or 0)
            branch = QuestionBranch.objects.create(
                question=question,
                next_question_id=next_q_id,
                priority=priority,
            )
            branch.required_options.set(option_ids)
            return JsonResponse(
                {
                    'ok': True,
                    'branch': {
                        'id': branch.id,
                        'required_option_ids': list(option_ids),
                        'next_question_id': next_q_id,
                        'priority': priority,
                    },
                }
            )

        if action == 'delete_branch':
            branch = get_object_or_404(QuestionBranch, id=data['branch_id'], question__questionnaire=questionnaire)
            branch.delete()
            return JsonResponse({'ok': True})

        if action == 'update_branch_priority':
            branch = get_object_or_404(QuestionBranch, id=data['branch_id'], question__questionnaire=questionnaire)
            branch.priority = int(data.get('priority', 0) or 0)
            branch.save(update_fields=['priority'])
            return JsonResponse({'ok': True, 'priority': branch.priority})

        return JsonResponse({'ok': False, 'error': 'Unknown action'}, status=400)

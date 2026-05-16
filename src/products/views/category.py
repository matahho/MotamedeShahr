from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404
from django.urls import reverse
from django.views import View
from products.models import Category
from questionnaires.models import Questionnaire, QuestionnaireSession, QuestionnaireSessionStatus


class CategorySelectionView(View):

    def get(self, request):
        categories = Category.objects.all()
        context = {
            'categories': categories,
        }
        return render(request, 'shop/homepage.html', context)

    def post(self, request):
        category_uuid = request.POST.get('category_uuid')
        category = get_object_or_404(Category, uuid=category_uuid)
        questionnaire = category.questionnaires.order_by('-version').first()

        if not questionnaire:
            return JsonResponse(
                {'status': 'error', 'error': 'No questionnaire available for this category'},
                status=404
            )

        questionnaire_session = QuestionnaireSession.objects.create(
            questionnaire=questionnaire,
            user=request.user if request.user.is_authenticated else None,
            status=QuestionnaireSessionStatus.IN_PROGRESS,
        )
        redirect_url = reverse(
            'questionnaires:product-questionnaires',
            kwargs={'questionnaire_session_uuid': str(questionnaire_session.uuid)}
        )
        return JsonResponse({'status': 'ok', 'redirect_url': redirect_url})


from django.shortcuts import render, get_object_or_404, redirect
from django.views import View
from products.models import Category
from questionnaires.models import Questionnaire, QuestionnaireSession, QuestionnaireSessionStatus, Question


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
        questionnaires = category.questionnaires.all().order_by("-version")
        if questionnaires:
            questionnaire: Questionnaire = questionnaires.first()
            questionnaire_session = QuestionnaireSession.objects.create(
                questionnaire=questionnaire,
                user=request.user if request.user.is_authenticated else None,
                status=QuestionnaireSessionStatus.IN_PROGRESS,

            )
            return redirect(to='questionnaires:product-questionnaires', questionnaire_session_uuid=questionnaire_session.uuid)


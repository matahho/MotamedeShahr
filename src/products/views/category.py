from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404
from django.urls import reverse
from django.views import View
from products.models import Category, ProductSuggestion
from products.models.suggestion import SuggestionType
import logging
from questionnaires.models import (
    QuestionnaireSession,
    QuestionnaireSessionStatus,
)

logger = logging.getLogger(__name__)


class CategorySelectionView(View):

    def _get_suggestions(self, suggestion_type):
        qs = (
            ProductSuggestion.objects.filter(suggestion_type=suggestion_type)
            .select_related('product', 'product__category')
            .prefetch_related('product__images')
        )
        suggestions = list(qs)
        for s in suggestions:
            s.product._prefetched_images = list(s.product.images.order_by('order'))
        return suggestions

    def get(self, request):
        categories = Category.objects.all().order_by('name')
        context = {
            'categories': categories,
            'green_suggestions': self._get_suggestions(SuggestionType.GREEN),
            'red_suggestions': self._get_suggestions(SuggestionType.RED),
        }
        return render(request, 'shop/homepage.html', context)

    def post(self, request):
        category_uuid = request.POST.get('category_uuid')
        category = get_object_or_404(Category, uuid=category_uuid)
        questionnaire = category.questionnaires.order_by('-modified').first()

        if not questionnaire:
            logger.error(f'No questionnaire available for this category: {category}')
            return JsonResponse(
                {
                    'status': 'error',
                    'error': 'No questionnaire available for this category',
                },
                status=404,
            )

        questionnaire_session = QuestionnaireSession.objects.create(
            questionnaire=questionnaire,
            user=request.user if request.user.is_authenticated else None,
            status=QuestionnaireSessionStatus.IN_PROGRESS,
        )
        questionnaire_redirect_url = reverse(
            'questionnaires:product-questionnaires',
            kwargs={'questionnaire_session_uuid': str(questionnaire_session.uuid)},
        )
        return JsonResponse({'status': 'ok', 'redirect_url': questionnaire_redirect_url})

from django.shortcuts import get_object_or_404, render
from django.views import View

from products.models import Product
from questionnaires.models import QuestionnaireSession, QuestionnaireSessionStatus


class SessionResultsView(View):

    def get(self, request, questionnaire_session_uuid):
        session = get_object_or_404(
            QuestionnaireSession,
            uuid=questionnaire_session_uuid,
            status=QuestionnaireSessionStatus.COMPLETED
        )
        category = session.questionnaire.category

        combined_filter = {}
        answers = session.answers.prefetch_related('selected_options').all()
        for answer in answers:
            for option in answer.selected_options.all():
                if option.product_filter:
                    combined_filter.update(option.product_filter)

        products = Product.objects.filter(category=category)
        if combined_filter:
            products = products.filter(attributes__contains=combined_filter)

        context = {
            'session': session,
            'category': category,
            'products': products[:24],
            'answers': answers,
            'has_filters': bool(combined_filter),
        }
        return render(request, 'shop/product_results.html', context)

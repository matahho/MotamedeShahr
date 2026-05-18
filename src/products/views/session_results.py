from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, render
from django.views import View

from products.models import Product, ProductImage
from questionnaires.models import QuestionnaireSession, QuestionnaireSessionStatus


class SessionResultsView(View):

    def get(self, request, questionnaire_session_uuid):
        session = get_object_or_404(
            QuestionnaireSession,
            uuid=questionnaire_session_uuid,
            status=QuestionnaireSessionStatus.COMPLETED
        )
        category = session.questionnaire.category

        # Build attribute filter from all selected options that have product_filter set
        combined_filter = {}
        answers = list(session.answers.prefetch_related('selected_options').order_by('question__order'))
        for answer in answers:
            for option in answer.selected_options.all():
                if option.product_filter:
                    combined_filter.update(option.product_filter)

        products = Product.objects.filter(category=category, is_available=True)
        if combined_filter:
            products = products.filter(attributes__contains=combined_filter)

        # Prefetch images into _prefetched_images so Product.primary_image avoids N+1
        image_prefetch = Prefetch(
            'images',
            queryset=ProductImage.objects.order_by('order'),
            to_attr='_prefetched_images',
        )
        # TODO : Add proper pagination mechanism
        products = list(products.prefetch_related(image_prefetch)[:24])

        context = {
            'session': session,
            'category': category,
            'products': products,
            'product_count': len(products),
            'answers': answers,
            'has_filters': bool(combined_filter),
        }
        return render(request, 'shop/product_results.html', context)

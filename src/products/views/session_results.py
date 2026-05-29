from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.views import View

from products.models import Product, ProductImage
from questionnaires.models import QuestionnaireSession, QuestionnaireSessionStatus

NUMBER_OF_RESULTS = 3


class SessionResultsView(View):

    def get(self, request, questionnaire_session_uuid):
        session = get_object_or_404(
            QuestionnaireSession,
            uuid=questionnaire_session_uuid,
            status=QuestionnaireSessionStatus.COMPLETED,
        )
        category = session.questionnaire.category

        # Build attribute filter from all selected options
        combined_filter = {}
        answers = list(
            session.answers.select_related('question').prefetch_related('selected_options').order_by('question__order')
        )
        for answer in answers:
            for option in answer.selected_options.all():
                if option.product_filter:
                    combined_filter.update(option.product_filter)

        search_query = request.GET.get('q', '').strip()
        products_qs = Product.objects.filter(category=category, is_available=True)
        if combined_filter:
            products_qs = products_qs.filter(attributes__contains=combined_filter)
        if search_query:
            products_qs = products_qs.filter(Q(title__icontains=search_query) | Q(description__icontains=search_query))
        products_qs = products_qs.order_by('attractiveness')[:NUMBER_OF_RESULTS]

        products = list(products_qs)

        # Prefetch primary images — avoids N+1
        product_ids = [p.pk for p in products]
        images_map: dict[int, list] = {}
        for img in ProductImage.objects.filter(product_id__in=product_ids).order_by('order'):
            images_map.setdefault(img.product_id, []).append(img)
        for product in products:
            product._prefetched_images = images_map.get(product.pk, [])

        context = {
            'session': session,
            'category': category,
            'products': products,
            'total_count': len(products),
            'answers': answers,
            'has_filters': bool(combined_filter),
            'search_query': search_query,
        }
        return render(request, 'shop/product_results.html', context)

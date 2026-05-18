from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from django.views import View

from products.models import Product, ProductImage
from questionnaires.models import QuestionnaireSession, QuestionnaireSessionStatus

PRODUCTS_PER_PAGE = 9


class SessionResultsView(View):

    def get(self, request, questionnaire_session_uuid):
        session = get_object_or_404(
            QuestionnaireSession,
            uuid=questionnaire_session_uuid,
            status=QuestionnaireSessionStatus.COMPLETED
        )
        category = session.questionnaire.category

        # Build attribute filter from all selected options
        combined_filter = {}
        answers = list(
            session.answers
            .select_related('question')
            .prefetch_related('selected_options')
            .order_by('question__order')
        )
        for answer in answers:
            for option in answer.selected_options.all():
                if option.product_filter:
                    combined_filter.update(option.product_filter)

        # Base queryset
        search_query = request.GET.get('q', '').strip()
        products_qs = Product.objects.filter(category=category, is_available=True)
        if combined_filter:
            products_qs = products_qs.filter(attributes__contains=combined_filter)
        if search_query:
            products_qs = products_qs.filter(
                Q(title__icontains=search_query) | Q(description__icontains=search_query)
            )
        products_qs = products_qs.order_by('title')

        # Paginate
        paginator = Paginator(products_qs, PRODUCTS_PER_PAGE)
        page_obj = paginator.get_page(request.GET.get('page', 1))

        # Prefetch primary images for this page only — avoids N+1
        page_ids = [p.pk for p in page_obj]
        images_map: dict[int, list] = {}
        for img in ProductImage.objects.filter(product_id__in=page_ids).order_by('order'):
            images_map.setdefault(img.product_id, []).append(img)
        for product in page_obj:
            product._prefetched_images = images_map.get(product.pk, [])

        context = {
            'session': session,
            'category': category,
            'products': page_obj,
            'page_obj': page_obj,
            'paginator': paginator,
            'total_count': paginator.count,
            'answers': answers,
            'has_filters': bool(combined_filter),
            'search_query': search_query,
        }
        return render(request, 'shop/product_results.html', context)

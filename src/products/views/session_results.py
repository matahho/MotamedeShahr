from django.db.models import Max, Q
from django.shortcuts import get_object_or_404, render
from django.views import View

from products.models import LeafProductMatch, Product, ProductImage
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

        answers = list(
            session.answers.select_related('question').prefetch_related('selected_options').order_by('question_id')
        )

        leaf_node = session.current_node
        ranked_ids = []
        if leaf_node is not None:
            leaf_answer = next((a for a in answers if a.question_id == leaf_node.question_id), None)
            if leaf_answer is not None:
                selected_option_ids = list(leaf_answer.selected_options.values_list('id', flat=True))
                if selected_option_ids:
                    ranked_ids = list(
                        LeafProductMatch.objects.filter(
                            node=leaf_node,
                            option_id__in=selected_option_ids,
                        )
                        .values('product_id')
                        .annotate(best=Max('priority'))
                        .order_by('-best', 'product_id')
                        .values_list('product_id', flat=True)
                    )

        has_filters = bool(ranked_ids)
        search_query = request.GET.get('q', '').strip()

        if ranked_ids:
            products_qs = Product.objects.filter(id__in=ranked_ids, is_available=True)
            order_index = {pid: idx for idx, pid in enumerate(ranked_ids)}
        else:
            products_qs = Product.objects.none()
            order_index = {}

        if search_query:
            products_qs = products_qs.filter(Q(title__icontains=search_query) | Q(description__icontains=search_query))

        products = list(products_qs)
        products.sort(key=lambda p: order_index.get(p.id, 0))
        products = products[:NUMBER_OF_RESULTS]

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
            'has_filters': has_filters,
            'search_query': search_query,
        }
        return render(request, 'shop/product_results.html', context)

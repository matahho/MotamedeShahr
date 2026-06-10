import json
import uuid as uuid_lib
from django.db.models import Count
from django.shortcuts import get_object_or_404, render
from django.views import View

from products.models import Product, ProductImage, Review
from products.models.review import ReviewStatus
from products.models.review_reaction import ReactionType
from questionnaires.models import QuestionnaireSession

NUMBER_OF_SIMILAR_PRODUCTS = 3


class ProductDetailView(View):

    def _get_similar_products(self, product):
        similar_qs = (
            Product.objects.filter(category=product.category, is_available=True)
            .exclude(pk=product.pk)
            .order_by('?')[:NUMBER_OF_SIMILAR_PRODUCTS]
        )
        similar_ids = [p.pk for p in similar_qs]
        sim_images_map: dict[int, list] = {}
        for img in ProductImage.objects.filter(product_id__in=similar_ids).order_by('order'):
            sim_images_map.setdefault(img.product_id, []).append(img)
        similar_products = list(similar_qs)
        for p in similar_products:
            p._prefetched_images = sim_images_map.get(p.pk, [])
        return similar_products

    def _get_price_history_json(self, product):
        history = list(product.price_history.values('price', 'recorded_at'))
        return json.dumps(
            [
                {
                    'price': float(entry['price']),
                    'date': entry['recorded_at'].strftime('%Y-%m-%d'),
                }
                for entry in history
            ]
        )

    def _get_special_deals_json(self, product):
        deals = list(product.special_deals.values('name', 'url', 'price', 'deal_date'))
        return json.dumps(
            [
                {
                    'name': d['name'],
                    'url': d['url'],
                    'price': float(d['price']),
                    'date': d['deal_date'].strftime('%Y-%m-%d'),
                }
                for d in deals
            ]
        )

    def _get_reviews(self, product):
        return (
            product.reviews.filter(status=ReviewStatus.APPROVED)
            .select_related('user')
            .prefetch_related('reactions')
            .annotate(total_reactions=Count('reactions'))
            .order_by('-total_reactions', '-created')
        )

    def _calculate_average_rating_of_reviews(self, reviews):
        avg_rating = None
        if reviews:
            avg_rating = round(sum(r.rating for r in reviews) / len(reviews), 1)
        return avg_rating

    def _get_session_and_answers(self, request):
        session_uuid = request.GET.get('session')
        if not session_uuid:
            return None, []
        try:
            uuid_lib.UUID(session_uuid)
        except (ValueError, TypeError):
            return None, []
        session = QuestionnaireSession.objects.filter(uuid=session_uuid).first()
        if not session:
            return None, []
        answers = list(
            session.answers.select_related('question').prefetch_related('selected_options').order_by('question__order')
        )
        return session, answers

    def get(self, request, product_uuid):
        from django.core.exceptions import ObjectDoesNotExist

        product = get_object_or_404(
            Product.objects.select_related('technical_review', 'overall_review').prefetch_related(
                'review_categories', 'technical_review__references', 'special_deals'
            ),
            uuid=product_uuid,
            is_available=True,
        )
        try:
            technical_review = product.technical_review
        except ObjectDoesNotExist:
            technical_review = None
        try:
            overall_review = product.overall_review
        except ObjectDoesNotExist:
            overall_review = None
        review_categories = list(product.review_categories.all())

        images = list(product.images.order_by('order'))
        primary_image = next((img for img in images if img.is_primary), images[0] if images else None)

        reviews = self._get_reviews(product)
        avg_rating = self._calculate_average_rating_of_reviews(reviews)

        user_review = None
        user_any_review = None
        user_reactions = {}
        if request.user.is_authenticated:
            user_review = reviews.filter(user=request.user).first()
            # Also fetch the user's review regardless of status (to show pending notice)
            user_any_review = Review.objects.filter(product=product, user=request.user).first()
            # Map review_id → reaction_type for this user
            from products.models import ReviewReaction

            user_reactions = {
                r.review_id: r.reaction_type
                for r in ReviewReaction.objects.filter(
                    user=request.user,
                    review__in=reviews,
                )
            }

        # Annotate each review with like/dislike counts and user's own reaction
        reviews_list = list(reviews)
        for review in reviews_list:
            all_reactions = review.reactions.all()
            review.likes_count = sum(1 for r in all_reactions if r.reaction_type == ReactionType.LIKE)
            review.dislikes_count = sum(1 for r in all_reactions if r.reaction_type == ReactionType.DISLIKE)
            review.user_reaction = user_reactions.get(review.pk)

        session, answers = self._get_session_and_answers(request)

        context = {
            'product': product,
            'images': images,
            'primary_image': primary_image,
            'similar_products': self._get_similar_products(product),
            'category': product.category,
            'reviews': reviews_list,
            'avg_rating': avg_rating,
            'user_review': user_review,
            'user_any_review': user_any_review,
            'price_history_json': self._get_price_history_json(product),
            'special_deals_json': self._get_special_deals_json(product),
            'fire_price_buy': float(product.fire_price_buy) if product.fire_price_buy else 'null',
            'fire_price_avoid': float(product.fire_price_avoid) if product.fire_price_avoid else 'null',
            'technical_review': technical_review,
            'overall_review': overall_review,
            'review_categories': review_categories,
            'session': session,
            'answers': answers,
        }
        return render(request, 'shop/product_detail.html', context)

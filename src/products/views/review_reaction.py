import json

from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views import View

from core.mixins import LoginRequiredMixin
from products.models import Product, Review, ReviewReaction
from products.models.review import ReviewStatus
from products.models.review_reaction import ReactionType


class ReviewReactionView(LoginRequiredMixin, View):

    def post(self, request, product_uuid, review_id):
        get_object_or_404(Product, uuid=product_uuid, is_available=True)
        review = get_object_or_404(Review, pk=review_id, product__uuid=product_uuid, status=ReviewStatus.APPROVED)

        try:
            data = json.loads(request.body)
        except (json.JSONDecodeError, ValueError):
            return JsonResponse({'error': 'invalid json'}, status=400)

        reaction_type = data.get('reaction')
        if reaction_type not in (ReactionType.LIKE, ReactionType.DISLIKE):
            return JsonResponse({'error': 'invalid reaction'}, status=400)

        existing = ReviewReaction.objects.filter(review=review, user=request.user).first()

        if existing:
            if existing.reaction_type == reaction_type:
                existing.delete()
                user_reaction = None
            else:
                existing.reaction_type = reaction_type
                existing.save(update_fields=['reaction_type'])
                user_reaction = reaction_type
        else:
            ReviewReaction.objects.create(review=review, user=request.user, reaction_type=reaction_type)
            user_reaction = reaction_type

        likes = review.reactions.filter(reaction_type=ReactionType.LIKE).count()
        dislikes = review.reactions.filter(reaction_type=ReactionType.DISLIKE).count()

        return JsonResponse({'likes': likes, 'dislikes': dislikes, 'user_reaction': user_reaction})

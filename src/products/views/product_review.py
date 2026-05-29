import json

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.utils.decorators import method_decorator
from django.views import View

from products.models import Product, Review


@method_decorator(login_required(login_url='/accounts/login/'), name='dispatch')
class ProductReviewView(View):

    def post(self, request, product_uuid):
        product = get_object_or_404(Product, uuid=product_uuid, is_available=True)
        rating = request.POST.get('rating')
        description = request.POST.get('description', '').strip()

        if rating and rating.isdigit() and 1 <= int(rating) <= 5:
            Review.objects.update_or_create(
                product=product,
                user=request.user,
                defaults={'rating': int(rating), 'description': description},
            )

        return redirect(f"{request.META.get('HTTP_REFERER', '/')}#reviews")

    def patch(self, request, product_uuid):
        product = get_object_or_404(Product, uuid=product_uuid, is_available=True)
        review = get_object_or_404(Review, product=product, user=request.user)

        try:
            data = json.loads(request.body)
        except (json.JSONDecodeError, ValueError):
            return JsonResponse({'error': 'invalid json'}, status=400)

        rating = data.get('rating')
        description = str(data.get('description', '')).strip()

        if not (isinstance(rating, int) and 1 <= rating <= 5):
            return JsonResponse({'error': 'invalid rating'}, status=400)

        review.rating = rating
        review.description = description
        review.save(update_fields=['rating', 'description'])

        return JsonResponse({'status': 'ok'})

    def delete(self, request, product_uuid):
        product = get_object_or_404(Product, uuid=product_uuid, is_available=True)
        review = get_object_or_404(Review, product=product, user=request.user)
        review.delete()
        return JsonResponse({'status': 'ok'})

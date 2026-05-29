import json
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.decorators import method_decorator
from django.views import View

from products.models import Product, ProductImage, Review
from products.models.product import ProductAttractiveness

NUMBER_OF_SIMILAR_PRODUCTS = 3


class ProductDetailView(View):

    def _get_similar_products(self, product):
        similar_qs = (
            Product.objects.filter(
                category=product.category, is_available=True, attractiveness=ProductAttractiveness.GREEN
            )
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

    def _get_reviews(self, product):
        return product.reviews.select_related('user').order_by('-created')

    def _calculate_average_rating_of_reviews(self, reviews):
        avg_rating = None
        if reviews:
            avg_rating = round(sum(r.rating for r in reviews) / len(reviews), 1)
        return avg_rating

    def get(self, request, product_uuid):
        product = get_object_or_404(Product, uuid=product_uuid, is_available=True)

        images = list(product.images.order_by('order'))
        primary_image = next((img for img in images if img.is_primary), images[0] if images else None)

        reviews = self._get_reviews(product)
        avg_rating = self._calculate_average_rating_of_reviews(reviews)

        user_review = None
        if request.user.is_authenticated:
            user_review = reviews.filter(user=request.user).first()

        context = {
            'product': product,
            'images': images,
            'primary_image': primary_image,
            'similar_products': self._get_similar_products(product),
            'category': product.category,
            'reviews': reviews,
            'avg_rating': avg_rating,
            'user_review': user_review,
            'price_history_json': self._get_price_history_json(product),
        }
        return render(request, 'shop/product_detail.html', context)


class ProductReviewCreationView(View):

    @method_decorator(login_required(login_url='/accounts/login/'))
    def post(self, request, product_uuid):
        product = get_object_or_404(Product, uuid=product_uuid)
        rating = request.POST.get('rating')
        description = request.POST.get('description', '').strip()

        if rating and rating.isdigit() and 1 <= int(rating) <= 5:
            Review.objects.update_or_create(
                product=product,
                user=request.user,
                defaults={'rating': int(rating), 'description': description},
            )

        return redirect(f"{request.META.get('HTTP_REFERER', '/')}#reviews")

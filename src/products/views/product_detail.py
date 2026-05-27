from django.shortcuts import get_object_or_404, render
from django.views import View

from products.models import Product, ProductImage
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

    def get(self, request, product_uuid):
        product = get_object_or_404(Product, uuid=product_uuid, is_available=True)

        images = list(product.images.order_by('order'))
        primary_image = next((img for img in images if img.is_primary), images[0] if images else None)

        context = {
            'product': product,
            'images': images,
            'primary_image': primary_image,
            'similar_products': self._get_similar_products(product),
            'category': product.category,
        }
        return render(request, 'shop/product_detail.html', context)

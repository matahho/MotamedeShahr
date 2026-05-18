from django.shortcuts import get_object_or_404, render
from django.views import View

from products.models import Product, ProductImage


class ProductDetailView(View):

    def get(self, request, product_uuid):
        product = get_object_or_404(Product, uuid=product_uuid, is_available=True)

        # All images for this product
        images = list(product.images.order_by('order'))
        primary_image = next((img for img in images if img.is_primary), images[0] if images else None)

        # Similar products: same category, exclude self, limit 3
        similar_qs = (
            Product.objects
            .filter(category=product.category, is_available=True)
            .exclude(pk=product.pk)
            .order_by('?')[:3]
        )
        similar_ids = [p.pk for p in similar_qs]
        sim_images_map: dict[int, list] = {}
        for img in ProductImage.objects.filter(product_id__in=similar_ids).order_by('order'):
            sim_images_map.setdefault(img.product_id, []).append(img)
        similar_products = list(similar_qs)
        for p in similar_products:
            p._prefetched_images = sim_images_map.get(p.pk, [])

        context = {
            'product': product,
            'images': images,
            'primary_image': primary_image,
            'similar_products': similar_products,
            'category': product.category,
        }
        return render(request, 'shop/product_detail.html', context)

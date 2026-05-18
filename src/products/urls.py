from django.urls import path

from .views import CategorySelectionView, ProductDetailView

app_name = "products"

urlpatterns = [
    path('', CategorySelectionView.as_view(), name='category-selection'),
    path('products/<uuid:product_uuid>/', ProductDetailView.as_view(), name='product-detail'),
]

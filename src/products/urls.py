from .views import CategorySelectionView
from django.urls import path

from .views.product_detail import ProductDetailView, ProductReviewCreationView
from .views.session_results import SessionResultsView

app_name = 'products'

urlpatterns = [
    path('', CategorySelectionView.as_view(), name='categories'),
    path(
        'results/<uuid:questionnaire_session_uuid>/',
        SessionResultsView.as_view(),
        name='session-results',
    ),
    path(
        'product/<uuid:product_uuid>/',
        ProductDetailView.as_view(),
        name='product-detail',
    ),
    path(
        'product/<uuid:product_uuid>/review/',
        ProductReviewCreationView.as_view(),
        name='product-review',
    ),
]

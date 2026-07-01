from .views import CategorySelectionView
from django.urls import path

from .views.edit_answer import EditAnswerView
from .views.product_detail import ProductDetailView
from .views.product_review import ProductReviewView
from .views.review_reaction import ReviewReactionView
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
        'results/<uuid:questionnaire_session_uuid>/edit-answer/',
        EditAnswerView.as_view(),
        name='edit-answer',
    ),
    path(
        'product/<uuid:product_uuid>/',
        ProductDetailView.as_view(),
        name='product-detail',
    ),
    path(
        'product/<uuid:product_uuid>/review/',
        ProductReviewView.as_view(),
        name='product-review',
    ),
    path(
        'product/<uuid:product_uuid>/review/<int:review_id>/react/',
        ReviewReactionView.as_view(),
        name='review-react',
    ),
]

from .views import CategorySelectionView
from django.urls import path

from .views.session_results import SessionResultsView

app_name = "products"

urlpatterns = [
    path('', CategorySelectionView.as_view(), name='category-selection'),
    path(
        'results/<uuid:questionnaire_session_uuid>/',
        SessionResultsView.as_view(),
        name='session-results',
    ),
]
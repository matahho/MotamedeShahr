from django.urls import path

from .views.product_questionnaire import ProductQuestionnaireView
from .views.session_results import SessionResultsView

app_name = "questionnaires"

urlpatterns = [
    path(
        'product-questionnaires/<uuid:questionnaire_session_uuid>/',
        ProductQuestionnaireView.as_view(),
        name='product-questionnaires',
    ),
    path(
        'results/<uuid:questionnaire_session_uuid>/',
        SessionResultsView.as_view(),
        name='session-results',
    ),
]

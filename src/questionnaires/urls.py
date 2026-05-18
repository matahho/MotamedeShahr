from django.urls import path

from .views.product_questionnaire import ProductQuestionnaireView
from products.views.session_results import SessionResultsView

app_name = "questionnaires"

urlpatterns = [
    path(
        'product-questionnaires/<uuid:questionnaire_session_uuid>/',
        ProductQuestionnaireView.as_view(),
        name='product-questionnaires',
    ),
]

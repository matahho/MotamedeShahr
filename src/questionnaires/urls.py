from django.urls import path
from .views.product_questionnaire import ProductQuestionnaireView

app_name = 'questionnaires'

urlpatterns = [
    path(
        'product-questionnaires/<uuid:questionnaire_session_uuid>/',
        ProductQuestionnaireView.as_view(),
        name='product-questionnaires',
    ),
]

import pytest
from django.urls import reverse

from questionnaires.models import QuestionnaireSession


class TestCategoryView:
    url_name = 'products:categories'

    @pytest.mark.django_db()
    def test_categoryExists_getCategories_allCategoriesListed(self, category, api_client_without_auth_header):
        response = api_client_without_auth_header.get(
            reverse(self.url_name),
        )
        assert response.context.get('categories') is not None
        assert list(response.context.get('categories')) == [category]
        assert response.status_code == 200

    @pytest.mark.django_db()
    def test_categoryWithoutAnyQuestionnaire_categoryQuestionnaireCalled_notFoundReturned(
        self, category, api_client_without_auth_header, snapshot
    ):
        assert QuestionnaireSession.objects.count() == 0
        response = api_client_without_auth_header.post(
            reverse(self.url_name),
            data={'category_uuid': category.uuid},
        )
        print(response.content)
        assert response.status_code == 404
        snapshot.assert_match(response.content)

        assert QuestionnaireSession.objects.count() == 0

    @pytest.mark.django_db()
    def test_categoryWithQuestionnaireExists_categoryQuestionnaireCalled_newQuestionnaireSessionCreated(
        self, category, api_client_without_auth_header, questionnaire
    ):
        assert QuestionnaireSession.objects.count() == 0

        response = api_client_without_auth_header.post(
            reverse(self.url_name),
            data={'category_uuid': category.uuid},
        )
        assert QuestionnaireSession.objects.count() == 1
        assert response.status_code == 200
        assert response.json().get('redirect_url') is not None

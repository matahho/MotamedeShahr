import pytest
from django.urls import reverse

from products.models import Product
from questionnaires.models import Answer, QuestionOption


class TestSessionResultsView:
    url_name = 'products:session-results'

    def _url(self, questionnaire_session):
        return reverse(self.url_name, kwargs={'questionnaire_session_uuid': str(questionnaire_session.uuid)})

    @pytest.mark.django_db()
    def test_sessionWithGivenUuidDoesNotExistInDatabase_userTriesToAccessSessionResultsPage_404StatusCodeIsReturned(
        self, api_client_without_auth_header
    ):
        import uuid

        response = api_client_without_auth_header.get(
            reverse(self.url_name, kwargs={'questionnaire_session_uuid': str(uuid.uuid4())})
        )
        assert response.status_code == 404

    @pytest.mark.django_db()
    def test_sessionIsStillInProgressAndNotYetCompleted_userTriesToAccessSessionResultsPage_404StatusCodeIsReturned(
        self, in_progress_questionnaire_session, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(self._url(in_progress_questionnaire_session))
        assert response.status_code == 404

    @pytest.mark.django_db()
    def test_sessionIsCompletedButNoProductsExist_userAccessesSessionResultsPage_emptyProductListIsReturned(
        self, completed_questionnaire_session, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))
        assert response.status_code == 200
        assert list(response.context['products']) == []
        assert response.context['total_count'] == 0

    @pytest.mark.django_db()
    def test_sessionIsCompletedAndAvailableProductExistsInCategory_userAccessesSessionResultPage_productAppearInResult(
        self, product, completed_questionnaire_session, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))
        assert response.status_code == 200
        assert product in list(response.context['products'])

    @pytest.mark.django_db()
    def test_sessionIsCompletedAndProductIsMarkedAsUnavailable_userAccessesSessionResult_unavailableProductIsExcluded(
        self, category, completed_questionnaire_session, api_client_without_auth_header
    ):
        unavailable = Product.objects.create(
            title='Unavailable Laptop',
            category=category,
            price=500,
            attributes={'producer': 'Dell'},
            is_available=False,
        )
        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))
        assert response.status_code == 200
        assert unavailable not in list(response.context['products'])

    @pytest.mark.django_db()
    def test_sessionAnsHasProductFilterMatchesProductAttributes_userAccessesSessionResultsPage_ProductAppearsInResult(
        self, question, product, completed_questionnaire_session, api_client_without_auth_header
    ):
        matching_option = QuestionOption.objects.create(
            question=question,
            value='Apple',
            order=3,
            product_filter={'producer': 'Apple'},
        )
        answer = Answer.objects.create(session=completed_questionnaire_session, question=question)
        answer.selected_options.set([matching_option])

        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))
        assert response.status_code == 200
        assert product in list(response.context['products'])
        assert response.context['has_filters'] is True

    @pytest.mark.django_db()
    def test_sessionAnsHasProductFilterDoesNotMatchProductAttribute_userTrySessionResult_nonMatchingProductExcluded(
        self, question, product, completed_questionnaire_session, api_client_without_auth_header
    ):
        non_matching_option = QuestionOption.objects.create(
            question=question,
            value='Samsung',
            order=3,
            product_filter={'producer': 'Samsung'},
        )
        answer = Answer.objects.create(session=completed_questionnaire_session, question=question)
        answer.selected_options.set([non_matching_option])

        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))
        assert response.status_code == 200
        assert product not in list(response.context['products'])
        assert response.context['has_filters'] is True

    @pytest.mark.django_db()
    def test_sessionAnswerHasOptionWithNoProductFilter_userAccessesSessionResult_hasFIltersIsFalseAndAllProductsShown(
        self, question, product, completed_questionnaire_session, api_client_without_auth_header
    ):
        option_with_no_filter = question.options.first()
        answer = Answer.objects.create(session=completed_questionnaire_session, question=question)
        answer.selected_options.set([option_with_no_filter])

        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))
        assert response.status_code == 200
        assert product in list(response.context['products'])
        assert response.context['has_filters'] is False

    @pytest.mark.django_db()
    def test_multipleProductsExistInCategory_userSearchesByExactProductTitle_onlyProductWithMatchingTitleIsReturned(
        self, category, product, completed_questionnaire_session, api_client_without_auth_header
    ):
        other = Product.objects.create(
            title='Dell XPS 15',
            category=category,
            price=800,
            attributes={'producer': 'Dell'},
            is_available=True,
        )
        url = self._url(completed_questionnaire_session) + '?q=Macbook'
        response = api_client_without_auth_header.get(url)
        assert response.status_code == 200
        results = list(response.context['products'])
        assert product in results
        assert other not in results

    @pytest.mark.django_db()
    def test_multipleProductsExist_userSearchesByWordInProductDescription_onlyProductWithMatchingDescriptionIsReturned(
        self, category, completed_questionnaire_session, api_client_without_auth_header
    ):
        matching = Product.objects.create(
            title='Laptop A',
            category=category,
            price=700,
            attributes={'producer': 'Apple'},
            description='Great for professional video editing workflows',
            is_available=True,
        )
        non_matching = Product.objects.create(
            title='Laptop B',
            category=category,
            price=600,
            attributes={'producer': 'Dell'},
            description='Entry level office laptop',
            is_available=True,
        )
        url = self._url(completed_questionnaire_session) + '?q=video+editing'
        response = api_client_without_auth_header.get(url)
        results = list(response.context['products'])
        assert matching in results
        assert non_matching not in results

    @pytest.mark.django_db()
    def test_sessionIsCompleted_userAccessesSessionResultsPage_contextContainsAllRequiredKeys(
        self, product, completed_questionnaire_session, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))
        assert response.status_code == 200
        assert response.context['session'] == completed_questionnaire_session
        assert response.context['category'] == completed_questionnaire_session.questionnaire.category
        assert response.context['search_query'] == ''
        assert response.context['has_filters'] is False
        assert 'products' in response.context
        assert 'total_count' in response.context
        assert 'paginator' in response.context

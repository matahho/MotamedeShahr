import pytest
from django.urls import reverse

from products.models import RecommendationTag


class TestRecommendationTagOnProductDetailPage:

    def _url(self, product):
        return reverse('products:product-detail', kwargs={'product_uuid': str(product.uuid)})

    @pytest.mark.django_db()
    def test_givenProductWithRecommendationTag_whenVisitorLoadsProductPage_thenProductInContextCarriesTheTag(
        self, product, api_client_without_auth_header
    ):
        product.recommendation_tag = RecommendationTag.OUR_CHOICE
        product.save()

        response = api_client_without_auth_header.get(self._url(product))

        assert response.status_code == 200
        assert response.context['product'].recommendation_tag == RecommendationTag.OUR_CHOICE

    @pytest.mark.django_db()
    def test_givenProductWithNoRecommendationTag_whenVisitorLoadsProductPage_thenTagFieldInContextIsNone(
        self, product, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(self._url(product))

        assert response.status_code == 200
        assert response.context['product'].recommendation_tag is None


class TestRecommendationTagOnSessionResultsPage:

    def _url(self, session):
        return reverse('products:session-results', kwargs={'questionnaire_session_uuid': str(session.uuid)})

    @pytest.mark.django_db()
    def test_givenProductWithRecommendationTagInSessionCategory_showResultsPage_thenProductAppearsWithItsTagInContext(
        self, product, completed_questionnaire_session, api_client_without_auth_header
    ):
        product.recommendation_tag = RecommendationTag.CHEAPEST_PRICE
        product.save()

        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))

        assert response.status_code == 200
        tagged = next((p for p in response.context['products'] if p.pk == product.pk), None)
        assert tagged is not None
        assert tagged.recommendation_tag == RecommendationTag.CHEAPEST_PRICE

    @pytest.mark.django_db()
    def test_givenProductWithNoRecommendationTag_whenVisitorLoadsResultsPage_thenProductTagFieldIsNoneInContext(
        self, product, completed_questionnaire_session, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))

        assert response.status_code == 200
        untagged = next((p for p in response.context['products'] if p.pk == product.pk), None)
        assert untagged is not None
        assert untagged.recommendation_tag is None

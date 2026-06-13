import pytest
from django.urls import reverse

from products.models import LeafProductMatch, RecommendationTag
from questionnaires.models import Answer


def _attach(question, session, product):
    """Wire `product` into `session`'s leaf-option recommendation list so it surfaces
    on the results page."""
    leaf = question.questionnaire.nodes.get(question=question)
    option = question.options.first()
    session.current_node = leaf
    session.save()
    answer = Answer.objects.create(session=session, question=question)
    answer.selected_options.set([option])
    LeafProductMatch.objects.create(node=leaf, option=option, product=product)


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
        self, question, product, completed_questionnaire_session, api_client_without_auth_header
    ):
        product.recommendation_tag = RecommendationTag.CHEAPEST_PRICE
        product.save()
        _attach(question, completed_questionnaire_session, product)

        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))

        assert response.status_code == 200
        tagged = next((p for p in response.context['products'] if p.pk == product.pk), None)
        assert tagged is not None
        assert tagged.recommendation_tag == RecommendationTag.CHEAPEST_PRICE

    @pytest.mark.django_db()
    def test_givenProductWithNoRecommendationTag_whenVisitorLoadsResultsPage_thenProductTagFieldIsNoneInContext(
        self, question, product, completed_questionnaire_session, api_client_without_auth_header
    ):
        _attach(question, completed_questionnaire_session, product)

        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))

        assert response.status_code == 200
        untagged = next((p for p in response.context['products'] if p.pk == product.pk), None)
        assert untagged is not None
        assert untagged.recommendation_tag is None

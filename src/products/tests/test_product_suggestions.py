import pytest
from django.urls import reverse

from products.models import ProductSuggestion
from products.models.suggestion import SuggestionType


class TestProductSuggestions:

    url = reverse('products:categories')

    @pytest.mark.django_db()
    def test_givenNoSuggestionsConfigured_whenVisitorLoadsHomepage_thenBothSuggestionListsAreEmpty(
        self, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(self.url)

        assert response.status_code == 200
        assert response.context['green_suggestions'] == []
        assert response.context['red_suggestions'] == []

    @pytest.mark.django_db()
    def test_givenProductMarkedAsGreenSuggestion_whenVisitorLoadsHomepage_thenProductAppearsInBuyTodayList(
        self, product, api_client_without_auth_header
    ):
        ProductSuggestion.objects.create(product=product, suggestion_type=SuggestionType.GREEN)

        response = api_client_without_auth_header.get(self.url)

        assert response.status_code == 200
        green_products = [s.product for s in response.context['green_suggestions']]
        assert product in green_products
        assert response.context['red_suggestions'] == []

    @pytest.mark.django_db()
    def test_givenProductMarkedAsRedSuggestion_whenVisitorLoadsHomepage_thenProductAppearsInAvoidList(
        self, product, api_client_without_auth_header
    ):
        ProductSuggestion.objects.create(product=product, suggestion_type=SuggestionType.RED)

        response = api_client_without_auth_header.get(self.url)

        assert response.status_code == 200
        red_products = [s.product for s in response.context['red_suggestions']]
        assert product in red_products
        assert response.context['green_suggestions'] == []

import pytest
from django.urls import reverse
from model_bakery import baker

from products.models import Product, ProductImage


class TestProductDetailView:
    url_name = 'products:product-detail'

    def _url(self, product):
        return reverse(self.url_name, kwargs={'product_uuid': str(product.uuid)})

    @pytest.mark.django_db()
    def test_productWithGivenUuidDoesNotExistInDatabase_userTriesToAccessProductDetailPage_404StatusCodeIsReturned(
        self, api_client_without_auth_header
    ):
        import uuid

        response = api_client_without_auth_header.get(
            reverse(self.url_name, kwargs={'product_uuid': str(uuid.uuid4())})
        )
        assert response.status_code == 404

    @pytest.mark.django_db()
    def test_productExistsButIsMarkedAsUnavailable_userTriesToAccessProductDetailPage_404StatusCodeIsReturned(
        self, category, api_client_without_auth_header
    ):
        unavailable = Product.objects.create(
            title='Unavailable Laptop',
            category=category,
            price=500,
            attributes={'producer': 'Dell'},
            is_available=False,
        )
        response = api_client_without_auth_header.get(self._url(unavailable))
        assert response.status_code == 404

    @pytest.mark.django_db()
    def test_productExistsAndIsAvailable_userAccessesProductDetailPage_200StatusCodeIsReturned(
        self, product, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(self._url(product))
        assert response.status_code == 200

    @pytest.mark.django_db()
    def test_productExistsAndIsAvailable_userAccessesProductDetailPage_correctProductAndCategoryAreInContext(
        self, product, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(self._url(product))
        assert response.context['product'] == product
        assert response.context['category'] == product.category

    @pytest.mark.django_db()
    def test_productHasMultipleImagesWithOnePrimary_userAccessesProductDetailPage_primaryImageIsReturnedInContext(
        self, product, api_client_without_auth_header
    ):
        baker.make(ProductImage, image='123', product=product, order=1, is_primary=False)
        primary = baker.make(ProductImage, image='456', product=product, order=2, is_primary=True)

        response = api_client_without_auth_header.get(self._url(product))
        assert response.context['primary_image'] == primary
        assert len(response.context['images']) == 2

    @pytest.mark.django_db()
    def test_productHasNoImages_userAccessesProductDetailPage_primaryImageIsNoneInContext(
        self, product, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(self._url(product))
        assert response.context['primary_image'] is None
        assert list(response.context['images']) == []

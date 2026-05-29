import json
import pytest
from django.urls import reverse

from products.models import Review


class TestProductReviewView:
    url_name = 'products:product-review'

    def _url(self, product):
        return reverse(self.url_name, kwargs={'product_uuid': str(product.uuid)})

    @pytest.mark.django_db()
    def test_unauthenticatedUser_submitsReview_redirectedToLoginPage(self, product, api_client_without_auth_header):
        response = api_client_without_auth_header.post(
            self._url(product), data={'rating': '4', 'description': 'Great product'}
        )
        assert response.status_code == 302
        assert '/accounts/login/' in response['Location']

    @pytest.mark.django_db()
    def test_authenticatedUser_submitsValidReview_ratingAndDescriptionAreSavedCorrectly(
        self, product, user, api_client_with_auth
    ):
        api_client_with_auth.post(self._url(product), data={'rating': '3', 'description': 'Average product'})
        review = Review.objects.get(product=product, user=user)
        assert review.rating == 3
        assert review.description == 'Average product'

    @pytest.mark.django_db()
    def test_authenticatedUser_submitsReviewWithInvalidRatingAbove5_reviewIsNotCreated(
        self, product, api_client_with_auth
    ):
        api_client_with_auth.post(self._url(product), data={'rating': '6', 'description': 'Too high'})
        assert Review.objects.count() == 0

    @pytest.mark.django_db()
    def test_authenticatedUser_submitsReviewWithRatingOfZero_reviewIsNotCreated(self, product, api_client_with_auth):
        api_client_with_auth.post(self._url(product), data={'rating': '0', 'description': 'Too low'})
        assert Review.objects.count() == 0

    @pytest.mark.django_db()
    def test_authenticatedUser_submitsReviewWithNonNumericRating_reviewIsNotCreated(
        self, product, api_client_with_auth
    ):
        api_client_with_auth.post(self._url(product), data={'rating': 'bad', 'description': 'Invalid'})
        assert Review.objects.count() == 0

    @pytest.mark.django_db()
    def test_authenticatedUser_submitsReviewTwiceForSameProduct_secondSubmitUpdatesExistingReview(
        self, product, user, api_client_with_auth
    ):
        api_client_with_auth.post(self._url(product), data={'rating': '2', 'description': 'Meh'})
        api_client_with_auth.post(self._url(product), data={'rating': '5', 'description': 'Changed my mind'})

        assert Review.objects.filter(product=product, user=user).count() == 1
        review = Review.objects.get(product=product, user=user)
        assert review.rating == 5
        assert review.description == 'Changed my mind'

    @pytest.mark.django_db()
    def test_authenticatedUser_submitsValidReview_responseRedirectsBackToProductPageWithReviewsAnchor(
        self, product, api_client_with_auth
    ):
        response = api_client_with_auth.post(
            self._url(product),
            data={'rating': '4', 'description': 'Good'},
            HTTP_REFERER=f'http://testserver/product/{product.uuid}/',
        )
        assert response.status_code == 302
        assert response['Location'].endswith('#reviews')

    @pytest.mark.django_db()
    def test_productDoesNotExist_authenticatedUserSubmitsReview_404IsReturned(self, api_client_with_auth, snapshot):
        import uuid

        url = reverse(self.url_name, kwargs={'product_uuid': str(uuid.uuid4())})
        response = api_client_with_auth.post(url, data={'rating': '3'})
        assert response.status_code == 404
        snapshot.assert_match(response.content)

    @pytest.mark.django_db()
    def test_unauthenticatedUser_sendsEditRequest_redirectedToLoginPage(self, product, api_client_without_auth_header):
        response = api_client_without_auth_header.patch(
            self._url(product),
            data=json.dumps({'rating': 4, 'description': 'Updated'}),
            content_type='application/json',
        )
        assert response.status_code == 302
        assert '/accounts/login/' in response['Location']

    @pytest.mark.django_db()
    def test_authenticatedUserWithExistingReview_sendsValidPatchRequest_reviewIsUpdatedInDatabase(
        self, product, user, api_client_with_auth
    ):
        Review.objects.create(product=product, user=user, rating=2, description='Old')

        api_client_with_auth.patch(
            self._url(product),
            data=json.dumps({'rating': 5, 'description': 'Updated!'}),
            content_type='application/json',
        )

        review = Review.objects.get(product=product, user=user)
        assert review.rating == 5
        assert review.description == 'Updated!'

    @pytest.mark.django_db()
    def test_authenticatedUserWithExistingReview_sendsValidPatchRequest_responseIsJsonOk(
        self, product, user, api_client_with_auth, snapshot
    ):
        Review.objects.create(product=product, user=user, rating=2, description='Old')

        response = api_client_with_auth.patch(
            self._url(product),
            data=json.dumps({'rating': 4, 'description': 'Better'}),
            content_type='application/json',
        )

        assert response.status_code == 200
        snapshot.assert_match(response.content)

    @pytest.mark.django_db()
    def test_authenticatedUserWithNoExistingReview_sendsEditRequest_404IsReturned(
        self, product, api_client_with_auth, snapshot
    ):
        response = api_client_with_auth.patch(
            self._url(product),
            data=json.dumps({'rating': 3, 'description': 'Ghost edit'}),
            content_type='application/json',
        )
        assert response.status_code == 404
        snapshot.assert_match(response.content)

    @pytest.mark.django_db()
    def test_authenticatedUserWithExistingReview_sendsInvalidRatingInPatchRequest_400WithErrorIsReturned(
        self, product, user, api_client_with_auth, snapshot
    ):
        Review.objects.create(product=product, user=user, rating=3, description='Ok')

        response = api_client_with_auth.patch(
            self._url(product),
            data=json.dumps({'rating': 99, 'description': 'Bad rating'}),
            content_type='application/json',
        )

        assert response.status_code == 400
        snapshot.assert_match(response.content)

    @pytest.mark.django_db()
    def test_authenticatedUserWithExistingReview_sendsMalformedJsonInPatchRequest_400WithErrorIsReturned(
        self, product, user, api_client_with_auth, snapshot
    ):
        Review.objects.create(product=product, user=user, rating=3, description='Ok')

        response = api_client_with_auth.patch(
            self._url(product),
            data='not valid json',
            content_type='application/json',
        )

        assert response.status_code == 400
        snapshot.assert_match(response.content)

    @pytest.mark.django_db()
    def test_unauthenticatedUser_sendsDeleteRequest_redirectedToLoginPage(
        self, product, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.delete(self._url(product))
        assert response.status_code == 302
        assert '/accounts/login/' in response['Location']

    @pytest.mark.django_db()
    def test_authenticatedUserWithExistingReview_sendsDeleteRequest_reviewIsRemovedFromDatabase(
        self, product, user, api_client_with_auth
    ):
        Review.objects.create(product=product, user=user, rating=4, description='Will be deleted')

        api_client_with_auth.delete(self._url(product))

        assert Review.objects.filter(product=product, user=user).exists() is False

    @pytest.mark.django_db()
    def test_authenticatedUserWithExistingReview_sendsDeleteRequest_responseIsJsonOk(
        self, product, user, api_client_with_auth, snapshot
    ):
        Review.objects.create(product=product, user=user, rating=4, description='Will be deleted')

        response = api_client_with_auth.delete(self._url(product))

        assert response.status_code == 200
        snapshot.assert_match(response.content)

    @pytest.mark.django_db()
    def test_authenticatedUserWithNoExistingReview_sendsDeleteRequest_404IsReturned(
        self, product, api_client_with_auth, snapshot
    ):
        response = api_client_with_auth.delete(self._url(product))
        assert response.status_code == 404
        snapshot.assert_match(response.content)

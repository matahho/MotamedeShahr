import json
import pytest
from django.urls import reverse
from model_bakery import baker

from products.models import Review, ReviewReaction
from products.models.review import ReviewStatus
from products.models.review_reaction import ReactionType


class TestReviewModeration:

    def _review_url(self, product):
        return reverse('products:product-review', kwargs={'product_uuid': str(product.uuid)})

    def _detail_url(self, product):
        return reverse('products:product-detail', kwargs={'product_uuid': str(product.uuid)})

    @pytest.mark.django_db()
    def test_givenAuthenticatedUserAndAvailableProduct_whenUserSubmitsReview_thenReviewIsCreatedWithPendingStatus(
        self, product, user, api_client_with_auth
    ):
        api_client_with_auth.post(self._review_url(product), data={'rating': '4', 'description': 'Great!'})

        review = Review.objects.get(product=product, user=user)
        assert review.status == ReviewStatus.PENDING

    @pytest.mark.django_db()
    def test_givenProductWithOnlyPendingReviews_whenVisitorLoadsProductPage_thenPublicReviewListIsEmpty(
        self, product, user, api_client_without_auth_header
    ):

        Review.objects.create(product=product, user=user, rating=4, status=ReviewStatus.PENDING)

        response = api_client_without_auth_header.get(self._detail_url(product))

        assert response.status_code == 200
        assert list(response.context['reviews']) == []

    @pytest.mark.django_db()
    def test_givenProductWithApprovedReview_whenVisitorLoadsProductPage_thenReviewAppearsInPublicList(
        self, product, user, api_client_without_auth_header
    ):
        review = Review.objects.create(product=product, user=user, rating=5, status=ReviewStatus.APPROVED)

        response = api_client_without_auth_header.get(self._detail_url(product))

        assert response.status_code == 200
        assert review in response.context['reviews']

    @pytest.mark.django_db()
    def test_givenProductWithDisapprovedReview_whenVisitorLoadsProductPage_thenReviewIsHiddenFromPublicList(
        self, product, user, api_client_without_auth_header
    ):
        Review.objects.create(product=product, user=user, rating=2, status=ReviewStatus.DISAPPROVED)

        response = api_client_without_auth_header.get(self._detail_url(product))

        assert response.status_code == 200
        assert list(response.context['reviews']) == []

    @pytest.mark.django_db()
    def test_givenUserWithPendingReview_whenUserLoadsProductPage_thenUserAnyReviewIsSetAndUserReviewIsNone(
        self, product, user, api_client_with_auth
    ):
        pending = Review.objects.create(product=product, user=user, rating=3, status=ReviewStatus.PENDING)

        response = api_client_with_auth.get(self._detail_url(product))

        assert response.context['user_any_review'] == pending
        assert response.context['user_review'] is None

    @pytest.mark.django_db()
    def test_givenUserWithApprovedReview_whenUserLoadsProductPage_thenBothContextKeysPointToThatReview(
        self, product, user, api_client_with_auth
    ):
        approved = Review.objects.create(product=product, user=user, rating=5, status=ReviewStatus.APPROVED)

        response = api_client_with_auth.get(self._detail_url(product))

        assert response.context['user_review'] == approved
        assert response.context['user_any_review'] == approved

    @pytest.mark.django_db()
    def test_givenUnauthenticatedVisitor_whenVisitorLoadsProductPage_thenBothUserReviewContextKeysAreNone(
        self, product, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(self._detail_url(product))

        assert response.context['user_review'] is None
        assert response.context['user_any_review'] is None

    @pytest.mark.django_db()
    def test_givenUserWithDisapprovedReview_whenUserResubmitsReview_thenStatusResetsToPending(
        self, product, user, api_client_with_auth
    ):
        Review.objects.create(product=product, user=user, rating=2, status=ReviewStatus.DISAPPROVED)

        api_client_with_auth.post(self._review_url(product), data={'rating': '5', 'description': 'Actually great!'})
        review = Review.objects.get(product=product, user=user)
        assert review.status == ReviewStatus.PENDING
        assert review.rating == 5
        assert Review.objects.filter(product=product, user=user).count() == 1

    @pytest.mark.django_db()
    def test_givenUserWithApprovedReview_whenUserEditsReviewViaPatch_thenStatusGoesBackToPending(
        self, product, user, api_client_with_auth
    ):
        Review.objects.create(product=product, user=user, rating=4, status=ReviewStatus.APPROVED)

        api_client_with_auth.patch(
            self._review_url(product),
            data=json.dumps({'rating': 3, 'description': 'Changed my mind'}),
            content_type='application/json',
        )

        review = Review.objects.get(product=product, user=user)
        assert review.status == ReviewStatus.PENDING

    @pytest.mark.django_db()
    def test_givenUserEditsApprovedReview_whenVisitorLoadsProductPage_thenEditedReviewDisappearsFromPublicList(
        self, product, user, api_client_with_auth, api_client_without_auth_header
    ):
        Review.objects.create(product=product, user=user, rating=4, status=ReviewStatus.APPROVED)

        api_client_with_auth.patch(
            self._review_url(product),
            data=json.dumps({'rating': 1, 'description': 'Actually terrible'}),
            content_type='application/json',
        )
        response = api_client_without_auth_header.get(self._detail_url(product))

        assert list(response.context['reviews']) == []

    @pytest.mark.django_db()
    def test_givenApprovedReviewsWithDifferentReactionCount_whenVisitorLoadsProductPage_thenMostEngagedReviewRanksFirst(
        self, product, api_client_without_auth_header
    ):
        author_a, author_b, author_c = (baker.make('accounts.User') for _ in range(3))
        reactor_1, reactor_2, reactor_3 = (baker.make('accounts.User') for _ in range(3))

        no_reactions = Review.objects.create(product=product, user=author_a, rating=3, status=ReviewStatus.APPROVED)
        one_reaction = Review.objects.create(product=product, user=author_b, rating=4, status=ReviewStatus.APPROVED)
        three_reactions = Review.objects.create(product=product, user=author_c, rating=5, status=ReviewStatus.APPROVED)

        ReviewReaction.objects.create(review=one_reaction, user=reactor_1, reaction_type=ReactionType.LIKE)
        ReviewReaction.objects.create(review=three_reactions, user=reactor_1, reaction_type=ReactionType.LIKE)
        ReviewReaction.objects.create(review=three_reactions, user=reactor_2, reaction_type=ReactionType.DISLIKE)
        ReviewReaction.objects.create(review=three_reactions, user=reactor_3, reaction_type=ReactionType.LIKE)

        response = api_client_without_auth_header.get(self._detail_url(product))

        reviews = list(response.context['reviews'])
        assert reviews[0] == three_reactions
        assert reviews[1] == one_reaction
        assert reviews[2] == no_reactions

import json
import pytest
from django.urls import reverse
from model_bakery import baker

from products.models import Review, ReviewReaction
from products.models.review import ReviewStatus
from products.models.review_reaction import ReactionType


class TestReviewReactions:

    def _url(self, product, review):
        return reverse(
            'products:review-react',
            kwargs={'product_uuid': str(product.uuid), 'review_id': review.pk},
        )

    def _make_approved_review(self, product):
        return Review.objects.create(
            product=product,
            user=baker.make('accounts.User'),
            rating=5,
            status=ReviewStatus.APPROVED,
        )

    @pytest.mark.django_db()
    def test_givenUnauthenticatedUser_whenTryingToLikeAReview_thenRedirectedToLoginPage(
        self, product, api_client_without_auth_header
    ):
        review = self._make_approved_review(product)

        response = api_client_without_auth_header.post(
            self._url(product, review),
            data=json.dumps({'reaction': 'like'}),
            content_type='application/json',
        )

        assert response.status_code == 302
        assert '/accounts/login/' in response['Location']

    @pytest.mark.django_db()
    def test_givenAuthenticatedUser_whenReactingToAPendingReview_thenReviewNotFoundAndReactionNotStored(
        self, product, api_client_with_auth
    ):
        pending = Review.objects.create(
            product=product,
            user=baker.make('accounts.User'),
            rating=3,
            status=ReviewStatus.PENDING,
        )
        response = api_client_with_auth.post(
            self._url(product, pending),
            data=json.dumps({'reaction': 'like'}),
            content_type='application/json',
        )

        assert response.status_code == 404
        assert ReviewReaction.objects.count() == 0

    @pytest.mark.django_db()
    def test_givenAuthenticatedUser_whenReactingToADisapprovedReview_thenReviewNotFoundAndReactionNotStored(
        self, product, api_client_with_auth
    ):
        disapproved = Review.objects.create(
            product=product,
            user=baker.make('accounts.User'),
            rating=1,
            status=ReviewStatus.DISAPPROVED,
        )

        response = api_client_with_auth.post(
            self._url(product, disapproved),
            data=json.dumps({'reaction': 'like'}),
            content_type='application/json',
        )

        assert response.status_code == 404
        assert ReviewReaction.objects.count() == 0

    @pytest.mark.django_db()
    def test_givenApprovedReviewWithNoReactions_whenAuthenticatedUserLikes_thenLikeIsStoredAndCountsAreCorrect(
        self, product, user, api_client_with_auth
    ):
        review = self._make_approved_review(product)

        response = api_client_with_auth.post(
            self._url(product, review),
            data=json.dumps({'reaction': 'like'}),
            content_type='application/json',
        )

        assert response.status_code == 200
        data = json.loads(response.content)
        assert data['likes'] == 1
        assert data['dislikes'] == 0
        assert data['user_reaction'] == 'like'
        assert ReviewReaction.objects.filter(review=review, user=user, reaction_type=ReactionType.LIKE).exists()

    @pytest.mark.django_db()
    def test_givenApprovedReviewWithNoReactions_whenAuthenticatedUserDislikes_thenDislikeIsStoredAndCountsAreCorrect(
        self, product, user, api_client_with_auth
    ):
        review = self._make_approved_review(product)

        response = api_client_with_auth.post(
            self._url(product, review),
            data=json.dumps({'reaction': 'dislike'}),
            content_type='application/json',
        )

        assert response.status_code == 200
        data = json.loads(response.content)
        assert data['likes'] == 0
        assert data['dislikes'] == 1
        assert data['user_reaction'] == 'dislike'
        assert ReviewReaction.objects.filter(review=review, user=user, reaction_type=ReactionType.DISLIKE).exists()

    @pytest.mark.django_db()
    def test_givenReviewWithReactionsFromOtherUsers_whenCurrentUserAlsoReacts_thenReturnedCountsIncludeAllUsers(
        self, product, user, api_client_with_auth
    ):
        review = self._make_approved_review(product)
        other_liker = baker.make('accounts.User')
        other_disliker = baker.make('accounts.User')
        ReviewReaction.objects.create(review=review, user=other_liker, reaction_type=ReactionType.LIKE)
        ReviewReaction.objects.create(review=review, user=other_disliker, reaction_type=ReactionType.DISLIKE)

        response = api_client_with_auth.post(
            self._url(product, review),
            data=json.dumps({'reaction': 'like'}),
            content_type='application/json',
        )

        data = json.loads(response.content)
        assert data['likes'] == 2
        assert data['dislikes'] == 1

    @pytest.mark.django_db()
    def test_givenUserHasAlreadyLikedAReview_whenUserLikesItAgain_thenLikeIsRemovedAndCountDropsToZero(
        self, product, user, api_client_with_auth
    ):
        review = self._make_approved_review(product)
        ReviewReaction.objects.create(review=review, user=user, reaction_type=ReactionType.LIKE)

        response = api_client_with_auth.post(
            self._url(product, review),
            data=json.dumps({'reaction': 'like'}),
            content_type='application/json',
        )

        assert response.status_code == 200
        data = json.loads(response.content)
        assert data['likes'] == 0
        assert data['user_reaction'] is None
        assert not ReviewReaction.objects.filter(review=review, user=user).exists()

    @pytest.mark.django_db()
    def test_givenUserHasAlreadyDislikedAReview_whenUserDislikesItAgain_thenDislikeIsRemovedAndCountDropsToZero(
        self, product, user, api_client_with_auth
    ):
        review = self._make_approved_review(product)
        ReviewReaction.objects.create(review=review, user=user, reaction_type=ReactionType.DISLIKE)

        response = api_client_with_auth.post(
            self._url(product, review),
            data=json.dumps({'reaction': 'dislike'}),
            content_type='application/json',
        )

        assert response.status_code == 200
        data = json.loads(response.content)
        assert data['dislikes'] == 0
        assert data['user_reaction'] is None
        assert not ReviewReaction.objects.filter(review=review, user=user).exists()

    @pytest.mark.django_db()
    def test_givenUserHasLikedAReview_whenUserDislikesIt_thenReactionSwitchesToDislikeWithNoDuplicateRecord(
        self, product, user, api_client_with_auth
    ):
        review = self._make_approved_review(product)
        ReviewReaction.objects.create(review=review, user=user, reaction_type=ReactionType.LIKE)

        response = api_client_with_auth.post(
            self._url(product, review),
            data=json.dumps({'reaction': 'dislike'}),
            content_type='application/json',
        )

        assert response.status_code == 200
        data = json.loads(response.content)
        assert data['likes'] == 0
        assert data['dislikes'] == 1
        assert data['user_reaction'] == 'dislike'
        assert ReviewReaction.objects.filter(review=review, user=user).count() == 1
        assert ReviewReaction.objects.get(review=review, user=user).reaction_type == ReactionType.DISLIKE

    @pytest.mark.django_db()
    def test_givenUserHasDislikedAReview_whenUserLikesIt_thenReactionSwitchesToLikeWithNoDuplicateRecord(
        self, product, user, api_client_with_auth
    ):
        review = self._make_approved_review(product)
        ReviewReaction.objects.create(review=review, user=user, reaction_type=ReactionType.DISLIKE)

        response = api_client_with_auth.post(
            self._url(product, review),
            data=json.dumps({'reaction': 'like'}),
            content_type='application/json',
        )

        assert response.status_code == 200
        data = json.loads(response.content)
        assert data['likes'] == 1
        assert data['dislikes'] == 0
        assert data['user_reaction'] == 'like'
        assert ReviewReaction.objects.filter(review=review, user=user).count() == 1
        assert ReviewReaction.objects.get(review=review, user=user).reaction_type == ReactionType.LIKE

    @pytest.mark.django_db()
    def test_givenAuthenticatedUser_whenSendingUnknownReactionType_then400ReturnedAndNoReactionStored(
        self, product, api_client_with_auth
    ):
        review = self._make_approved_review(product)

        response = api_client_with_auth.post(
            self._url(product, review),
            data=json.dumps({'reaction': 'love'}),
            content_type='application/json',
        )

        assert response.status_code == 400
        assert json.loads(response.content)['error'] == 'invalid reaction'
        assert ReviewReaction.objects.count() == 0

    @pytest.mark.django_db()
    def test_givenAuthenticatedUser_whenSendingMalformedJsonBody_then400ReturnedAndNoReactionStored(
        self, product, api_client_with_auth
    ):

        review = self._make_approved_review(product)

        response = api_client_with_auth.post(
            self._url(product, review),
            data='this is not json',
            content_type='application/json',
        )

        assert response.status_code == 400
        assert ReviewReaction.objects.count() == 0

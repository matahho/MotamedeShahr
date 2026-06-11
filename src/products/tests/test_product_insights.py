import pytest
from django.urls import reverse
from model_bakery import baker

from products.models import Review, ReviewCategory, OverallReview, TechnicalReview, TechnicalReviewReference
from products.models.review import ReviewStatus
from products.models.review_category import Sentiment


class TestProductDetailTechnicalReview:

    def _url(self, product):
        return reverse('products:product-detail', kwargs={'product_uuid': str(product.uuid)})

    @pytest.mark.django_db()
    def test_givenProductWithNoTechnicalReview_whenVisitorLoadsProductPage_thenTechnicalReviewContextKeyIsNone(
        self, product, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(self._url(product))

        assert response.status_code == 200
        assert response.context['technical_review'] is None

    @pytest.mark.django_db()
    def test_givenProductWithTechnicalReview_whenVisitorLoadsProductPage_thenRateAndDescriptionAreExposedInContext(
        self, product, api_client_without_auth_header
    ):
        TechnicalReview.objects.create(product=product, rate=4, description='Solid build quality overall.')

        response = api_client_without_auth_header.get(self._url(product))

        assert response.status_code == 200
        tech = response.context['technical_review']
        assert tech is not None
        assert tech.rate == 4
        assert tech.description == 'Solid build quality overall.'

    @pytest.mark.django_db()
    def test_productWithTechnicalReviewAndLink_VisitorLoadsProductPage_LinkIsExposedInContext(
        self, product, api_client_without_auth_header
    ):
        tr = TechnicalReview.objects.create(product=product, rate=3, description='Decent.')
        TechnicalReviewReference.objects.create(
            technical_review=tr,
            name='Spec sheet',
            url='https://www.example.com',
        )

        response = api_client_without_auth_header.get(self._url(product))

        assert response.status_code == 200
        tech = response.context['technical_review']
        assert tech is not None
        references = list(tech.references.all())
        assert len(references) == 1
        assert references[0].name == 'Spec sheet'
        assert references[0].url == 'https://www.example.com'

    @pytest.mark.django_db()
    def test_givenProductWithTechnicalReviewRateOfFive_whenVisitorLoadsProductPage_thenRateInContextIsStillFive(
        self, product, api_client_without_auth_header
    ):
        TechnicalReview.objects.create(product=product, rate=5, description='Best in class.')

        response = api_client_without_auth_header.get(self._url(product))

        assert response.context['technical_review'].rate == 5


class TestProductDetailCustomerSummaryPanel:
    """Product page behaviour for the overall review summary and review categories."""

    def _url(self, product):
        return reverse('products:product-detail', kwargs={'product_uuid': str(product.uuid)})

    @pytest.mark.django_db()
    def test_givenProductWithNoOverallReview_whenVisitorLoadsProductPage_thenOverallReviewContextKeyIsNone(
        self, product, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(self._url(product))

        assert response.status_code == 200
        assert response.context['overall_review'] is None

    @pytest.mark.django_db()
    def test_givenProductWithOverallReview_whenVisitorLoadsProductPage_thenSummaryTextIsExposedInContext(
        self, product, api_client_without_auth_header
    ):
        OverallReview.objects.create(product=product, summary='Customers appreciate the durability and value.')

        response = api_client_without_auth_header.get(self._url(product))

        assert response.status_code == 200
        overall = response.context['overall_review']
        assert overall is not None
        assert overall.summary == 'Customers appreciate the durability and value.'

    @pytest.mark.django_db()
    def test_givenProductWithNoReviewCategories_whenVisitorLoadsProductPage_thenReviewCategoriesInContextIsEmpty(
        self, product, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(self._url(product))

        assert response.status_code == 200
        assert response.context['review_categories'] == []

    @pytest.mark.django_db()
    def test_givenProductWithThreeReviewCategories_whenVisitorLoadsProductPage_thenAllThreeCategoriesAppearInContext(
        self, product, api_client_without_auth_header
    ):
        ReviewCategory.objects.create(product=product, name='Compatibility', sentiment=Sentiment.POSITIVE)
        ReviewCategory.objects.create(product=product, name='Build Quality', sentiment=Sentiment.POSITIVE)
        ReviewCategory.objects.create(product=product, name='Durability', sentiment=Sentiment.NEUTRAL)

        response = api_client_without_auth_header.get(self._url(product))

        category_names = {cat.name for cat in response.context['review_categories']}
        assert category_names == {'Compatibility', 'Build Quality', 'Durability'}

    @pytest.mark.django_db()
    def test_givenMixedSentimentCategories_whenVisitorLoadsProductPage_thenEachCategoryRetainsItsCorrectSentiment(
        self, product, api_client_without_auth_header
    ):
        ReviewCategory.objects.create(product=product, name='Performance', sentiment=Sentiment.POSITIVE)
        ReviewCategory.objects.create(product=product, name='Price', sentiment=Sentiment.NEGATIVE)
        ReviewCategory.objects.create(product=product, name='Size', sentiment=Sentiment.NEUTRAL)

        response = api_client_without_auth_header.get(self._url(product))

        sentiment_by_name = {cat.name: cat.sentiment for cat in response.context['review_categories']}
        assert sentiment_by_name['Performance'] == Sentiment.POSITIVE
        assert sentiment_by_name['Price'] == Sentiment.NEGATIVE
        assert sentiment_by_name['Size'] == Sentiment.NEUTRAL

    @pytest.mark.django_db()
    def test_givenCategoryWithMoreInfoLink_whenVisitorLoadsProductPage_thenLinkIsAccessibleFromContext(
        self, product, api_client_without_auth_header
    ):
        ReviewCategory.objects.create(
            product=product, name='Appearance', sentiment=Sentiment.POSITIVE, link='https://example.com/appearance'
        )

        response = api_client_without_auth_header.get(self._url(product))

        cat = response.context['review_categories'][0]
        assert cat.link == 'https://example.com/appearance'

    @pytest.mark.django_db()
    def test_givenProductWithAllThreeInsightDataSets_whenVisitorLoadsProductPage_thenAllThreeContextKeysArePopulated(
        self, product, api_client_without_auth_header
    ):
        TechnicalReview.objects.create(product=product, rate=5, description='Excellent engineering.')
        OverallReview.objects.create(product=product, summary='Widely praised for its performance.')
        ReviewCategory.objects.create(product=product, name='Battery Life', sentiment=Sentiment.POSITIVE)

        response = api_client_without_auth_header.get(self._url(product))

        assert response.context['technical_review'] is not None
        assert response.context['overall_review'] is not None
        assert len(response.context['review_categories']) == 1


class TestReviewCategoryMentionCountOnProductPage:
    """Behaviour of the mention count shown next to each review category tag."""

    def _url(self, product):
        return reverse('products:product-detail', kwargs={'product_uuid': str(product.uuid)})

    @pytest.mark.django_db()
    def test_givenCategoryWithNoTaggedReviews_whenVisitorLoadsProductPage_thenMentionCountIsZero(
        self, product, api_client_without_auth_header
    ):
        ReviewCategory.objects.create(product=product, name='Connectivity', sentiment=Sentiment.POSITIVE)

        response = api_client_without_auth_header.get(self._url(product))

        cat = response.context['review_categories'][0]
        assert cat.mention_count == 0

    @pytest.mark.django_db()
    def test_givenTwoReviewsTaggedWithSameCategory_whenVisitorLoadsProductPage_thenMentionCountIsTwo(
        self, product, user, api_client_without_auth_header
    ):
        second_user = baker.make('accounts.User')
        category = ReviewCategory.objects.create(product=product, name='Value', sentiment=Sentiment.POSITIVE)
        review_a = Review.objects.create(product=product, user=user, rating=5, status=ReviewStatus.APPROVED)
        review_b = Review.objects.create(product=product, user=second_user, rating=4, status=ReviewStatus.APPROVED)
        review_a.tags.add(category)
        review_b.tags.add(category)

        response = api_client_without_auth_header.get(self._url(product))

        cat = response.context['review_categories'][0]
        assert cat.mention_count == 2

    @pytest.mark.django_db()
    def test_givenTwoCategoriesAndOneReviewTaggedWithFirst_whenUserLoadsProductPage_thenSecondCategoryCountRemainsZero(
        self, product, user, api_client_without_auth_header
    ):
        tagged_cat = ReviewCategory.objects.create(product=product, name='Design', sentiment=Sentiment.POSITIVE)
        ReviewCategory.objects.create(product=product, name='Noise', sentiment=Sentiment.NEGATIVE)
        review = Review.objects.create(product=product, user=user, rating=4, status=ReviewStatus.APPROVED)
        review.tags.add(tagged_cat)

        response = api_client_without_auth_header.get(self._url(product))

        counts = {cat.name: cat.mention_count for cat in response.context['review_categories']}
        assert counts['Design'] == 1
        assert counts['Noise'] == 0

    @pytest.mark.django_db()
    def test_givenOneReviewTaggedWithTwoCategories_whenVisitorLoadsProductPage_thenBothCategoriesCountThatReview(
        self, product, user, api_client_without_auth_header
    ):
        cat_a = ReviewCategory.objects.create(product=product, name='Portability', sentiment=Sentiment.POSITIVE)
        cat_b = ReviewCategory.objects.create(product=product, name='Screen Quality', sentiment=Sentiment.POSITIVE)
        review = Review.objects.create(product=product, user=user, rating=5, status=ReviewStatus.APPROVED)
        review.tags.add(cat_a, cat_b)

        response = api_client_without_auth_header.get(self._url(product))

        counts = {cat.name: cat.mention_count for cat in response.context['review_categories']}
        assert counts['Portability'] == 1
        assert counts['Screen Quality'] == 1

    @pytest.mark.django_db()
    def test_givenCategoryTaggedByReviewsOfTwoProducts_whenEachProductPageIsLoaded_thenCountsAreIsolatedByProduct(
        self, category, api_client_without_auth_header
    ):
        product_a = baker.make('products.Product', category=category, is_available=True)
        product_b = baker.make('products.Product', category=category, is_available=True)
        user_a, user_b, user_c = (baker.make('accounts.User') for _ in range(3))

        cat_a = ReviewCategory.objects.create(product=product_a, name='Speed', sentiment=Sentiment.POSITIVE)
        cat_b = ReviewCategory.objects.create(product=product_b, name='Speed', sentiment=Sentiment.POSITIVE)

        review_on_a = Review.objects.create(product=product_a, user=user_a, rating=5, status=ReviewStatus.APPROVED)
        review_on_b_1 = Review.objects.create(product=product_b, user=user_b, rating=4, status=ReviewStatus.APPROVED)
        review_on_b_2 = Review.objects.create(product=product_b, user=user_c, rating=3, status=ReviewStatus.APPROVED)
        review_on_a.tags.add(cat_a)
        review_on_b_1.tags.add(cat_b)
        review_on_b_2.tags.add(cat_b)

        url_a = reverse('products:product-detail', kwargs={'product_uuid': str(product_a.uuid)})
        url_b = reverse('products:product-detail', kwargs={'product_uuid': str(product_b.uuid)})
        response_a = api_client_without_auth_header.get(url_a)
        response_b = api_client_without_auth_header.get(url_b)

        count_a = response_a.context['review_categories'][0].mention_count
        count_b = response_b.context['review_categories'][0].mention_count
        assert count_a == 1
        assert count_b == 2

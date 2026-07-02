import uuid

import pytest
from django.urls import reverse
from model_bakery import baker

from products.models import Product, ProductImage
from questionnaires.models import Answer, QuestionnaireSession, QuestionnaireSessionStatus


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

    @pytest.mark.django_db()
    def test_validSessionUuidPassedAsQueryParam_userAccessesProductDetailPage_answersAreInContext(
        self, product, question, api_client_without_auth_header
    ):
        session = baker.make(
            QuestionnaireSession,
            questionnaire=question.questionnaire,
            status=QuestionnaireSessionStatus.COMPLETED,
        )
        answer = Answer.objects.create(session=session, question=question)
        selected_option = question.options.first()
        answer.selected_options.add(selected_option)

        response = api_client_without_auth_header.get(f'{self._url(product)}?session={session.uuid}')

        assert response.status_code == 200
        assert response.context['session'] == session
        assert list(response.context['answers']) == [answer]

    @pytest.mark.django_db()
    def test_sessionHasBranchingPath_userAccessesProductDetailPage_answersOrderedByFlowNotQuestionId(
        self, product, branching_tree, api_client_without_auth_header
    ):
        # Flow A visits Q1 → Q2 → Q3; node_history drives the display order.
        session = QuestionnaireSession.objects.create(
            questionnaire=branching_tree.questionnaire,
            status=QuestionnaireSessionStatus.COMPLETED,
        )
        session.current_node = branching_tree.n3
        session.node_history = [branching_tree.n1.id, branching_tree.n2.id, branching_tree.n3.id]
        session.save()
        for q, opt in [
            (branching_tree.Q1, branching_tree.a1),
            (branching_tree.Q2, branching_tree.b1),
            (branching_tree.Q3, branching_tree.c1),
        ]:
            answer = Answer.objects.create(session=session, question=q)
            answer.selected_options.add(opt)

        response = api_client_without_auth_header.get(f'{self._url(product)}?session={session.uuid}')

        assert response.status_code == 200
        answers = response.context['answers']
        assert [a.question_id for a in answers] == [
            branching_tree.Q1.id,
            branching_tree.Q2.id,
            branching_tree.Q3.id,
        ]
        # Only the chosen option is exposed per answer.
        assert list(answers[0].selected_options.all()) == [branching_tree.a1]

    @pytest.mark.django_db()
    def test_noSessionQueryParam_userAccessesProductDetailPage_answersAreEmptyInContext(
        self, product, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(self._url(product))

        assert response.status_code == 200
        assert response.context['session'] is None
        assert response.context['answers'] == []

    @pytest.mark.django_db()
    def test_unknownSessionUuidPassedAsQueryParam_userAccessesProductDetailPage_answersAreEmptyInContext(
        self, product, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(f'{self._url(product)}?session={uuid.uuid4()}')

        assert response.status_code == 200
        assert response.context['session'] is None
        assert response.context['answers'] == []

    @pytest.mark.django_db()
    def test_malformedSessionUuidPassedAsQueryParam_userAccessesProductDetailPage_answersAreEmptyInContext(
        self, product, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(f'{self._url(product)}?session=not-a-uuid')

        assert response.status_code == 200
        assert response.context['session'] is None
        assert response.context['answers'] == []

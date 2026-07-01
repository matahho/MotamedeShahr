import uuid

import pytest
from django.urls import reverse

from products.models import LeafProductMatch, Product
from questionnaires.models import Answer, QuestionOption


def _leaf_node(question):
    return question.questionnaire.nodes.get(question=question)


def _complete_at_leaf(session, question, selected_option):
    """Mark `session` as completed at `question`'s leaf node with `selected_option`
    picked. Returns the leaf node, the answer, and the option."""
    leaf_node = _leaf_node(question)
    session.current_node = leaf_node
    session.save()
    answer = Answer.objects.create(session=session, question=question)
    answer.selected_options.set([selected_option])
    return leaf_node, answer


class TestSessionResultsView:
    url_name = 'products:session-results'

    def _url(self, questionnaire_session):
        return reverse(self.url_name, kwargs={'questionnaire_session_uuid': str(questionnaire_session.uuid)})

    @pytest.mark.django_db()
    def test_sessionWithGivenUuidDoesNotExistInDatabase_userTriesToAccessSessionResultsPage_404StatusCodeIsReturned(
        self, api_client_without_auth_header
    ):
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
    def test_sessionIsCompletedButNoMatchesExist_userAccessesSessionResultsPage_emptyProductListIsReturned(
        self, completed_questionnaire_session, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))
        assert response.status_code == 200
        assert list(response.context['products']) == []
        assert response.context['total_count'] == 0
        assert response.context['has_filters'] is False

    @pytest.mark.django_db()
    def test_leafOptionIsMatchedToProduct_userAccessesSessionResultsPage_productAppearsInResults(
        self, question, product, completed_questionnaire_session, api_client_without_auth_header
    ):
        selected = question.options.first()
        leaf_node, _ = _complete_at_leaf(completed_questionnaire_session, question, selected)
        LeafProductMatch.objects.create(node=leaf_node, option=selected, product=product)

        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))
        assert response.status_code == 200
        assert product in list(response.context['products'])
        assert response.context['has_filters'] is True

    @pytest.mark.django_db()
    def test_leafOptionIsMatchedButProductIsUnavailable_userAccessesSessionResult_unavailableProductIsExcluded(
        self, question, category, completed_questionnaire_session, api_client_without_auth_header
    ):
        unavailable = Product.objects.create(
            title='Unavailable Laptop',
            category=category,
            price=500,
            is_available=False,
        )
        selected = question.options.first()
        leaf_node, _ = _complete_at_leaf(completed_questionnaire_session, question, selected)
        LeafProductMatch.objects.create(node=leaf_node, option=selected, product=unavailable)

        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))
        assert response.status_code == 200
        assert unavailable not in list(response.context['products'])

    @pytest.mark.django_db()
    def test_otherOptionIsMatched_userPicksDifferentOption_matchedProductIsExcluded(
        self, question, product, completed_questionnaire_session, api_client_without_auth_header
    ):
        picked = question.options.first()
        other = QuestionOption.objects.create(question=question, text='Other')
        leaf_node, _ = _complete_at_leaf(completed_questionnaire_session, question, picked)
        LeafProductMatch.objects.create(node=leaf_node, option=other, product=product)

        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))
        assert response.status_code == 200
        assert product not in list(response.context['products'])
        assert response.context['has_filters'] is False

    @pytest.mark.django_db()
    def test_higherPriorityMatchExists_userAccessesResults_productsAreOrderedByPriority(
        self, question, category, completed_questionnaire_session, api_client_without_auth_header
    ):
        low = Product.objects.create(title='Low priority', category=category, price=100, is_available=True)
        high = Product.objects.create(title='High priority', category=category, price=200, is_available=True)
        selected = question.options.first()
        leaf_node, _ = _complete_at_leaf(completed_questionnaire_session, question, selected)
        LeafProductMatch.objects.create(node=leaf_node, option=selected, product=low, priority=1)
        LeafProductMatch.objects.create(node=leaf_node, option=selected, product=high, priority=10)

        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))
        products = list(response.context['products'])
        assert products.index(high) < products.index(low)

    @pytest.mark.django_db()
    def test_multipleMatchedProductsExist_userSearchesByExactTitle_onlyProductWithMatchingTitleIsReturned(
        self, question, product, category, completed_questionnaire_session, api_client_without_auth_header
    ):
        other = Product.objects.create(title='Dell XPS 15', category=category, price=800, is_available=True)
        selected = question.options.first()
        leaf_node, _ = _complete_at_leaf(completed_questionnaire_session, question, selected)
        LeafProductMatch.objects.create(node=leaf_node, option=selected, product=product)
        LeafProductMatch.objects.create(node=leaf_node, option=selected, product=other)

        url = self._url(completed_questionnaire_session) + '?q=Macbook'
        response = api_client_without_auth_header.get(url)
        results = list(response.context['products'])
        assert product in results
        assert other not in results

    @pytest.mark.django_db()
    def test_multipleMatchedProductsExist_userSearchesByWordInDescription_onlyDescriptionMatchIsReturned(
        self, question, category, completed_questionnaire_session, api_client_without_auth_header
    ):
        matching = Product.objects.create(
            title='Laptop A',
            category=category,
            price=700,
            description='Great for professional video editing workflows',
            is_available=True,
        )
        non_matching = Product.objects.create(
            title='Laptop B',
            category=category,
            price=600,
            description='Entry level office laptop',
            is_available=True,
        )
        selected = question.options.first()
        leaf_node, _ = _complete_at_leaf(completed_questionnaire_session, question, selected)
        LeafProductMatch.objects.create(node=leaf_node, option=selected, product=matching)
        LeafProductMatch.objects.create(node=leaf_node, option=selected, product=non_matching)

        url = self._url(completed_questionnaire_session) + '?q=video+editing'
        response = api_client_without_auth_header.get(url)
        results = list(response.context['products'])
        assert matching in results
        assert non_matching not in results

    @pytest.mark.django_db()
    def test_sessionIsCompleted_userAccessesSessionResultsPage_contextContainsAllRequiredKeys(
        self, completed_questionnaire_session, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))
        assert response.status_code == 200
        assert response.context['session'] == completed_questionnaire_session
        assert response.context['category'] == completed_questionnaire_session.questionnaire.category
        assert response.context['search_query'] == ''
        assert response.context['has_filters'] is False
        assert 'products' in response.context
        assert 'total_count' in response.context

    @pytest.mark.django_db()
    def test_sessionCompletedWithAnswers_userAccessesResults_qaBlocksBuiltAndComplete(
        self, question, completed_questionnaire_session, api_client_without_auth_header
    ):
        selected = question.options.first()
        _complete_at_leaf(completed_questionnaire_session, question, selected)

        response = api_client_without_auth_header.get(self._url(completed_questionnaire_session))
        assert response.status_code == 200
        assert response.context['is_complete'] is True
        assert response.context['pending_node'] is None
        blocks = response.context['qa_blocks']
        assert len(blocks) == 1
        assert blocks[0]['question'] == question
        # All options are exposed for editing, not just the selected one.
        assert len(blocks[0]['options']) == question.options.count()
        assert selected.id in blocks[0]['selected_ids']

    @pytest.mark.django_db()
    def test_sessionMidEditWithUnansweredCurrentNode_userAccessesResults_pendingStateShown(
        self, branching_tree, api_client_without_auth_header
    ):
        from questionnaires.models import Answer, QuestionnaireSession, QuestionnaireSessionStatus

        session = QuestionnaireSession.objects.create(
            questionnaire=branching_tree.questionnaire,
            status=QuestionnaireSessionStatus.COMPLETED,
        )
        session.current_node = branching_tree.n2  # unanswered pending node
        session.node_history = [branching_tree.n1.id]
        session.save()
        answer = Answer.objects.create(session=session, question=branching_tree.Q1)
        answer.selected_options.set([branching_tree.a1])

        response = api_client_without_auth_header.get(self._url(session))
        assert response.status_code == 200
        assert response.context['is_complete'] is False
        assert response.context['pending_node'] == branching_tree.n2
        assert list(response.context['products']) == []
        # One answered block + the active pending block.
        blocks = response.context['qa_blocks']
        assert blocks[-1]['active'] is True
        assert blocks[-1]['node'] == branching_tree.n2

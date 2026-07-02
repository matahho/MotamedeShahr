import json
import uuid

import pytest
from django.urls import reverse

from products.models import LeafProductMatch, Product
from questionnaires.models import Answer, QuestionnaireSession, QuestionnaireSessionStatus


def _session(tree, status=QuestionnaireSessionStatus.COMPLETED):
    return QuestionnaireSession.objects.create(questionnaire=tree.questionnaire, status=status)


def _answer(session, question, options):
    answer, _ = Answer.objects.get_or_create(session=session, question=question)
    answer.selected_options.set(options)
    return answer


def _complete_flow_a(tree):
    """Q1=a1 → Q2=b1 → Q3=[c1] (leaf n3)."""
    session = _session(tree)
    session.current_node = tree.n3
    session.node_history = [tree.n1.id, tree.n2.id, tree.n3.id]
    session.save()
    _answer(session, tree.Q1, [tree.a1])
    _answer(session, tree.Q2, [tree.b1])
    _answer(session, tree.Q3, [tree.c1])
    return session


def _complete_flow_b(tree):
    """Q1=a2 → Q4=d1 (leaf nB)."""
    session = _session(tree)
    session.current_node = tree.nB
    session.node_history = [tree.n1.id, tree.nB.id]
    session.save()
    _answer(session, tree.Q1, [tree.a2])
    _answer(session, tree.Q4, [tree.d1])
    return session


class TestEditAnswerView:
    url_name = 'products:edit-answer'

    def _url(self, session):
        return reverse(self.url_name, kwargs={'questionnaire_session_uuid': str(session.uuid)})

    def _post(self, client, session, node_id, option_ids):
        return client.post(
            self._url(session),
            data=json.dumps({'node_id': node_id, 'option_ids': option_ids}),
            content_type='application/json',
        )

    @pytest.mark.django_db()
    def test_sessionIsInProgress_userEditsAnswer_404Returned(self, branching_tree, api_client_without_auth_header):
        session = _session(branching_tree, status=QuestionnaireSessionStatus.IN_PROGRESS)
        response = self._post(api_client_without_auth_header, session, branching_tree.n1.id, [branching_tree.a1.id])
        assert response.status_code == 404

    @pytest.mark.django_db()
    def test_sessionDoesNotExist_userEditsAnswer_404Returned(self, api_client_without_auth_header):
        url = reverse(self.url_name, kwargs={'questionnaire_session_uuid': str(uuid.uuid4())})
        response = api_client_without_auth_header.post(
            url, data=json.dumps({'node_id': 1, 'option_ids': [1]}), content_type='application/json'
        )
        assert response.status_code == 404

    @pytest.mark.django_db()
    def test_nodeNotInAnsweredPath_userEditsAnswer_400Returned(self, branching_tree, api_client_without_auth_header):
        session = _complete_flow_a(branching_tree)
        # nB is not part of flow A's path and is not the current node.
        response = self._post(api_client_without_auth_header, session, branching_tree.nB.id, [branching_tree.d1.id])
        assert response.status_code == 400

    @pytest.mark.django_db()
    def test_optionDoesNotBelongToQuestion_userEditsAnswer_400Returned(
        self, branching_tree, api_client_without_auth_header
    ):
        session = _complete_flow_a(branching_tree)
        # Editing n1 (Q1) but sending a Q2 option.
        response = self._post(api_client_without_auth_header, session, branching_tree.n1.id, [branching_tree.b1.id])
        assert response.status_code == 400

    @pytest.mark.django_db()
    def test_sameOptionReselectedOnLeaf_userEditsAnswer_noOpAndNothingRemoved(
        self, branching_tree, api_client_without_auth_header
    ):
        session = _complete_flow_a(branching_tree)
        response = self._post(api_client_without_auth_header, session, branching_tree.n3.id, [branching_tree.c1.id])
        assert response.status_code == 200
        data = response.json()
        assert data['is_noop'] is True
        assert data['removed_node_ids'] == []

    @pytest.mark.django_db()
    def test_earlierSingleChoiceChanged_userEditsAnswer_downstreamClearedAndNextQuestionReturned(
        self, branching_tree, api_client_without_auth_header
    ):
        session = _complete_flow_b(branching_tree)  # ends at nB via a2
        response = self._post(api_client_without_auth_header, session, branching_tree.n1.id, [branching_tree.a1.id])
        assert response.status_code == 200
        data = response.json()
        assert data['complete'] is False
        assert data['next_node_id'] == branching_tree.n2.id
        assert data['next_question_html']
        assert data['removed_node_ids'] == [branching_tree.nB.id]
        # Downstream Q4 answer removed; flow moved to n2 (pending).
        assert not Answer.objects.filter(session=session, question=branching_tree.Q4).exists()
        session.refresh_from_db()
        assert session.current_node_id == branching_tree.n2.id
        assert session.node_history == [branching_tree.n1.id]

    @pytest.mark.django_db()
    def test_leafOptionChanged_userEditsAnswer_completeTrueAndProductsUpdated(
        self, branching_tree, category, api_client_without_auth_header
    ):
        session = _complete_flow_a(branching_tree)
        product_c2 = Product.objects.create(title='Chosen-by-c2', category=category, price=300, is_available=True)
        LeafProductMatch.objects.create(node=branching_tree.n3, option=branching_tree.c2, product=product_c2)
        response = self._post(api_client_without_auth_header, session, branching_tree.n3.id, [branching_tree.c2.id])
        assert response.status_code == 200
        data = response.json()
        assert data['complete'] is True
        assert data['total_count'] == 1
        assert 'Chosen-by-c2' in data['products_html']

    @pytest.mark.django_db()
    def test_multiChoiceLeafSubmitted_userEditsAnswer_allSelectedOptionsSaved(
        self, branching_tree, api_client_without_auth_header
    ):
        session = _complete_flow_a(branching_tree)
        response = self._post(
            api_client_without_auth_header,
            session,
            branching_tree.n3.id,
            [branching_tree.c1.id, branching_tree.c2.id],
        )
        assert response.status_code == 200
        answer = Answer.objects.get(session=session, question=branching_tree.Q3)
        assert set(answer.selected_options.values_list('id', flat=True)) == {
            branching_tree.c1.id,
            branching_tree.c2.id,
        }

    @pytest.mark.django_db()
    def test_singleChoiceGivenMultipleOptions_userEditsAnswer_truncatedToOne(
        self, branching_tree, api_client_without_auth_header
    ):
        session = _complete_flow_b(branching_tree)
        self._post(
            api_client_without_auth_header,
            session,
            branching_tree.n1.id,
            [branching_tree.a1.id, branching_tree.a2.id],
        )
        answer = Answer.objects.get(session=session, question=branching_tree.Q1)
        assert list(answer.selected_options.values_list('id', flat=True)) == [branching_tree.a1.id]

    @pytest.mark.django_db()
    def test_pendingQuestionAnswered_flowContinuesToLeaf_productsRendered(
        self, branching_tree, product, api_client_without_auth_header
    ):
        LeafProductMatch.objects.create(node=branching_tree.n3, option=branching_tree.c1, product=product)
        session = _complete_flow_b(branching_tree)

        # 1) Change Q1 a2 → a1, moving into the a1 branch (pending n2).
        step1 = self._post(api_client_without_auth_header, session, branching_tree.n1.id, [branching_tree.a1.id]).json()
        assert step1['complete'] is False and step1['next_node_id'] == branching_tree.n2.id

        # 2) Answer pending Q2 = b1 → pending n3.
        step2 = self._post(api_client_without_auth_header, session, branching_tree.n2.id, [branching_tree.b1.id]).json()
        assert step2['complete'] is False and step2['next_node_id'] == branching_tree.n3.id

        # 3) Answer pending leaf Q3 = c1 → complete, products rendered.
        step3 = self._post(api_client_without_auth_header, session, branching_tree.n3.id, [branching_tree.c1.id]).json()
        assert step3['complete'] is True
        assert product.title in step3['products_html']

    @pytest.mark.django_db()
    def test_questionReusedAcrossNodes_downstreamEdit_upstreamAnswerNotDeleted(
        self, branching_tree, api_client_without_auth_header
    ):
        from questionnaires.models import (
            Question,
            QuestionnaireNode,
            QuestionOption,
            QuestionType,
        )

        q = branching_tree.questionnaire
        Qs = Question.objects.create(text='Qs', questionnaire=q, question_type=QuestionType.single_choice)
        s1 = QuestionOption.objects.create(question=Qs, text='s1')
        Qb = Question.objects.create(text='Qb', questionnaire=q, question_type=QuestionType.single_choice)
        t1 = QuestionOption.objects.create(question=Qb, text='t1')
        t2 = QuestionOption.objects.create(question=Qb, text='t2')

        m1 = QuestionnaireNode.objects.create(questionnaire=q, question=Qs, parent=None)
        m2 = QuestionnaireNode.objects.create(questionnaire=q, question=Qb, parent=m1)
        m2.required_options.set([s1])
        m3 = QuestionnaireNode.objects.create(questionnaire=q, question=Qs, parent=m2)  # reuse Qs
        m3.required_options.set([t1])

        session = _session(branching_tree)
        session.current_node = m3
        session.node_history = [m1.id, m2.id, m3.id]
        session.save()
        _answer(session, Qs, [s1])
        _answer(session, Qb, [t1])

        # Edit the middle node m2 → t2 (m2 has no child requiring t2 → becomes leaf).
        response = self._post(api_client_without_auth_header, session, m2.id, [t2.id])
        assert response.status_code == 200
        # Qs is retained upstream (m1) so its shared answer must survive.
        assert Answer.objects.filter(session=session, question=Qs).exists()

    @pytest.mark.django_db()
    def test_legacySessionMissingLeafInHistory_userEditsLeaf_editSucceeds(
        self, branching_tree, api_client_without_auth_header
    ):
        session = _complete_flow_a(branching_tree)
        session.node_history = [branching_tree.n1.id, branching_tree.n2.id]  # leaf n3 missing
        session.save()

        response = self._post(api_client_without_auth_header, session, branching_tree.n3.id, [branching_tree.c2.id])
        assert response.status_code == 200
        assert response.json()['status'] == 'ok'


class TestEditableQuestionBlockRendering:
    """The editable block partial exposes every option with the chosen one checked."""

    @pytest.mark.django_db()
    def test_singleChoiceBlock_rendered_hasRadiosWithSelectedChecked(self, branching_tree):
        from django.template.loader import render_to_string

        block = {
            'node': branching_tree.n1,
            'question': branching_tree.Q1,
            'options': list(branching_tree.Q1.options.order_by('id')),
            'selected_ids': {branching_tree.a1.id},
            'active': True,
        }
        html = render_to_string('includes/editable_question_block.html', {'block': block})

        assert f'data-node-id="{branching_tree.n1.id}"' in html
        assert 'sidebar-answer--active' in html
        assert branching_tree.Q1.text in html
        assert html.count('type="radio"') == branching_tree.Q1.options.count()
        # The chosen option is checked; single-choice has no Update button.
        assert html.count('checked') == 1
        assert 'btn-edit-submit' not in html

    @pytest.mark.django_db()
    def test_multiChoiceBlock_rendered_hasCheckboxesAndUpdateButton(self, branching_tree):
        from django.template.loader import render_to_string

        block = {
            'node': branching_tree.n3,
            'question': branching_tree.Q3,
            'options': list(branching_tree.Q3.options.order_by('id')),
            'selected_ids': {branching_tree.c1.id},
            'active': False,
        }
        html = render_to_string('includes/editable_question_block.html', {'block': block})

        assert html.count('type="checkbox"') == branching_tree.Q3.options.count()
        assert 'btn-edit-submit' in html

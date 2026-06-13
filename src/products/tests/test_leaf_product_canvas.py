import json

import pytest
from django.test import Client
from django.urls import reverse
from model_bakery import baker

from products.models import Category, LeafProductMatch, Product
from questionnaires.models import (
    Question,
    QuestionnaireNode,
    QuestionOption,
    QuestionType,
)


@pytest.fixture
def admin_client():
    admin = baker.make('accounts.User', is_staff=True, is_superuser=True)
    client = Client()
    client.force_login(admin)
    return client


def _url(questionnaire):
    return reverse(
        'admin:questionnaire_product_matcher',
        kwargs={'questionnaire_id': questionnaire.id},
    )


def _post(client, questionnaire, payload):
    return client.post(_url(questionnaire), data=json.dumps(payload), content_type='application/json')


class TestLeafProductCanvasGET:

    @pytest.mark.django_db()
    def test_canvasGetReturns200_withAllRequiredContextKeys(self, admin_client, questionnaire, question, product):
        response = admin_client.get(_url(questionnaire))
        assert response.status_code == 200
        ctx = response.context
        assert ctx['questionnaire'] == questionnaire
        assert ctx['category'] == questionnaire.category
        for key in ('products_json', 'questions_json', 'nodes_json', 'matches_json'):
            assert key in ctx

    @pytest.mark.django_db()
    def test_productsLibraryIsFilteredToCategoryOfQuestionnaire(self, admin_client, questionnaire, product):
        other_cat = Category.objects.create(name='other', slug='other')
        foreign = Product.objects.create(title='Foreign', category=other_cat, price=99, is_available=True)
        response = admin_client.get(_url(questionnaire))
        products = json.loads(response.context['products_json'])
        ids = {p['id'] for p in products}
        assert product.id in ids
        assert foreign.id not in ids

    @pytest.mark.django_db()
    def test_leafFlagIsSetCorrectlyOnNodes(self, admin_client, questionnaire, question):
        leaf = question.questionnaire.nodes.get(question=question)
        child_question = Question.objects.create(
            text='child', questionnaire=questionnaire, question_type=QuestionType.single_choice
        )
        QuestionnaireNode.objects.create(questionnaire=questionnaire, question=child_question, parent=leaf)

        response = admin_client.get(_url(questionnaire))
        nodes = {n['id']: n for n in json.loads(response.context['nodes_json'])}
        # `leaf` is now internal
        assert nodes[leaf.id]['is_leaf'] is False


class TestLeafProductCanvasAttachAction:

    @pytest.mark.django_db()
    def test_validAttachPayload_createsMatchAndReturnsIt(self, admin_client, questionnaire, question, product):
        leaf = question.questionnaire.nodes.get(question=question)
        option = question.options.first()
        response = _post(
            admin_client,
            questionnaire,
            {
                'action': 'attach_product',
                'node_id': leaf.id,
                'option_id': option.id,
                'product_id': product.id,
                'priority': 3,
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body['ok'] is True
        assert LeafProductMatch.objects.filter(
            node=leaf,
            option=option,
            product=product,
            priority=3,
        ).exists()

    @pytest.mark.django_db()
    def test_attachOnNonLeafNode_returns400(self, admin_client, questionnaire, question, product):
        leaf = question.questionnaire.nodes.get(question=question)
        child = QuestionnaireNode.objects.create(questionnaire=questionnaire, question=question, parent=leaf)
        option = question.options.first()
        response = _post(
            admin_client,
            questionnaire,
            {
                'action': 'attach_product',
                'node_id': leaf.id,  # has a child now → not a leaf
                'option_id': option.id,
                'product_id': product.id,
            },
        )
        assert response.status_code == 400
        assert not LeafProductMatch.objects.filter(node=leaf).exists()
        assert child.pk  # silence flake

    @pytest.mark.django_db()
    def test_attachOptionFromAnotherQuestion_returns400(self, admin_client, questionnaire, question, product):
        leaf = question.questionnaire.nodes.get(question=question)
        unrelated = Question.objects.create(
            text='unrelated', questionnaire=questionnaire, question_type=QuestionType.single_choice
        )
        foreign_opt = QuestionOption.objects.create(question=unrelated, text='X')
        response = _post(
            admin_client,
            questionnaire,
            {
                'action': 'attach_product',
                'node_id': leaf.id,
                'option_id': foreign_opt.id,
                'product_id': product.id,
            },
        )
        assert response.status_code == 400

    @pytest.mark.django_db()
    def test_attachCrossCategoryProduct_returns400(self, admin_client, questionnaire, question):
        leaf = question.questionnaire.nodes.get(question=question)
        option = question.options.first()
        other_cat = Category.objects.create(name='other', slug='other')
        foreign = Product.objects.create(title='Foreign', category=other_cat, price=99, is_available=True)
        response = _post(
            admin_client,
            questionnaire,
            {
                'action': 'attach_product',
                'node_id': leaf.id,
                'option_id': option.id,
                'product_id': foreign.id,
            },
        )
        assert response.status_code == 400
        assert not LeafProductMatch.objects.exists()


class TestLeafProductCanvasDetachAction:

    @pytest.mark.django_db()
    def test_detachExistingMatch_removesIt(self, admin_client, questionnaire, question, product):
        leaf = question.questionnaire.nodes.get(question=question)
        option = question.options.first()
        match = LeafProductMatch.objects.create(node=leaf, option=option, product=product)
        response = _post(
            admin_client,
            questionnaire,
            {
                'action': 'detach_product',
                'match_id': match.id,
            },
        )
        assert response.status_code == 200
        assert response.json()['ok'] is True
        assert not LeafProductMatch.objects.filter(id=match.id).exists()


class TestLeafProductCanvasUpdatePriority:

    @pytest.mark.django_db()
    def test_updatePriority_persistsNewValue(self, admin_client, questionnaire, question, product):
        leaf = question.questionnaire.nodes.get(question=question)
        option = question.options.first()
        match = LeafProductMatch.objects.create(node=leaf, option=option, product=product, priority=0)
        response = _post(
            admin_client,
            questionnaire,
            {
                'action': 'update_priority',
                'match_id': match.id,
                'priority': 7,
            },
        )
        assert response.status_code == 200
        match.refresh_from_db()
        assert match.priority == 7


class TestLeafProductCanvasUnknownAction:

    @pytest.mark.django_db()
    def test_unknownAction_returns400(self, admin_client, questionnaire):
        response = _post(admin_client, questionnaire, {'action': 'bogus'})
        assert response.status_code == 400

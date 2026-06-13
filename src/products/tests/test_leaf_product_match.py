import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from products.models import Category, LeafProductMatch, Product
from questionnaires.models import (
    Question,
    QuestionnaireNode,
    QuestionOption,
    QuestionType,
)


class TestLeafProductMatch:

    @pytest.mark.django_db()
    def test_validLeafAndOptionAndProduct_clean_passesWithoutRaising(self, question, product):
        leaf = question.questionnaire.nodes.get(question=question)
        option = question.options.first()
        match = LeafProductMatch(node=leaf, option=option, product=product)
        match.full_clean()

    @pytest.mark.django_db()
    def test_nodeIsNotALeafBecauseItHasChildren_clean_raisesValidationError(self, question, product):
        leaf = question.questionnaire.nodes.get(question=question)
        # Promote `leaf` to internal by giving it a child node
        QuestionnaireNode.objects.create(questionnaire=question.questionnaire, question=question, parent=leaf)
        option = question.options.first()
        match = LeafProductMatch(node=leaf, option=option, product=product)
        with pytest.raises(ValidationError) as exc:
            match.full_clean()
        assert 'node' in exc.value.message_dict

    @pytest.mark.django_db()
    def test_optionBelongsToAnotherQuestion_clean_raisesValidationError(self, question, product):
        leaf = question.questionnaire.nodes.get(question=question)
        unrelated_question = Question.objects.create(
            text='Unrelated',
            questionnaire=question.questionnaire,
            question_type=QuestionType.single_choice,
        )
        foreign_option = QuestionOption.objects.create(question=unrelated_question, text='X')
        match = LeafProductMatch(node=leaf, option=foreign_option, product=product)
        with pytest.raises(ValidationError) as exc:
            match.full_clean()
        assert 'option' in exc.value.message_dict

    @pytest.mark.django_db()
    def test_productBelongsToAnotherCategory_clean_raisesValidationError(self, question):
        leaf = question.questionnaire.nodes.get(question=question)
        option = question.options.first()
        other_category = Category.objects.create(name='other', slug='other')
        other_product = Product.objects.create(
            title='Foreign',
            category=other_category,
            price=10,
            is_available=True,
        )
        match = LeafProductMatch(node=leaf, option=option, product=other_product)
        with pytest.raises(ValidationError) as exc:
            match.full_clean()
        assert 'product' in exc.value.message_dict

    @pytest.mark.django_db()
    def test_duplicateMatchForSameNodeOptionProduct_create_raisesIntegrityError(self, question, product):
        leaf = question.questionnaire.nodes.get(question=question)
        option = question.options.first()
        LeafProductMatch.objects.create(node=leaf, option=option, product=product)
        with pytest.raises(IntegrityError):
            LeafProductMatch.objects.create(node=leaf, option=option, product=product)

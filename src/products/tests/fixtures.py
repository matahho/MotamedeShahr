from types import SimpleNamespace

import pytest

from products.models import Product, Category
from questionnaires.models import (
    Question,
    Questionnaire,
    QuestionnaireNode,
    QuestionOption,
    QuestionType,
)


@pytest.fixture
def category() -> Category:
    return Category.objects.create(
        uuid='145d82eb-d412-47c9-bd48-246ac20e3d0f',
        name='laptops',
        slug='laptop',
    )


@pytest.fixture
def branching_tree(category):
    """A small branching questionnaire tree used to exercise inline editing.

    n1(Q1) ─ a1 ─▶ n2(Q2) ─ b1 ─▶ n3(Q3, multi)   [leaf]
              └── a2 ─▶ nB(Q4)                      [leaf]
    """
    q = Questionnaire.objects.create(name='Tree', category=category)

    Q1 = Question.objects.create(text='Q1', questionnaire=q, question_type=QuestionType.single_choice)
    a1 = QuestionOption.objects.create(question=Q1, text='a1')
    a2 = QuestionOption.objects.create(question=Q1, text='a2')

    Q2 = Question.objects.create(text='Q2', questionnaire=q, question_type=QuestionType.single_choice)
    b1 = QuestionOption.objects.create(question=Q2, text='b1')
    b2 = QuestionOption.objects.create(question=Q2, text='b2')

    Q3 = Question.objects.create(text='Q3', questionnaire=q, question_type=QuestionType.multiple_choices)
    c1 = QuestionOption.objects.create(question=Q3, text='c1')
    c2 = QuestionOption.objects.create(question=Q3, text='c2')

    Q4 = Question.objects.create(text='Q4', questionnaire=q, question_type=QuestionType.single_choice)
    d1 = QuestionOption.objects.create(question=Q4, text='d1')
    d2 = QuestionOption.objects.create(question=Q4, text='d2')

    n1 = QuestionnaireNode.objects.create(questionnaire=q, question=Q1, parent=None)
    n2 = QuestionnaireNode.objects.create(questionnaire=q, question=Q2, parent=n1)
    n2.required_options.set([a1])
    n3 = QuestionnaireNode.objects.create(questionnaire=q, question=Q3, parent=n2)
    n3.required_options.set([b1])
    nB = QuestionnaireNode.objects.create(questionnaire=q, question=Q4, parent=n1)
    nB.required_options.set([a2])

    return SimpleNamespace(
        questionnaire=q,
        Q1=Q1,
        a1=a1,
        a2=a2,
        Q2=Q2,
        b1=b1,
        b2=b2,
        Q3=Q3,
        c1=c1,
        c2=c2,
        Q4=Q4,
        d1=d1,
        d2=d2,
        n1=n1,
        n2=n2,
        n3=n3,
        nB=nB,
    )


@pytest.fixture
def product(category) -> Product:
    return Product.objects.create(
        uuid='035a6fb8-5459-45a2-b348-4d3ed801e83d',
        title='Macbook Pro M4Pro',
        category=category,
        price=1000,
        tags=['M4Pro', 'MacOS'],
        is_available=True,
    )

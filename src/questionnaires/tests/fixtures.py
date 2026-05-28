import pytest

from questionnaires.models import Questionnaire, Question, QuestionType, QuestionOption


@pytest.fixture
def questionnaire(category):
    return Questionnaire.objects.create(
        name='Laptop Questionnaire Version-1',
        category=category,
        version=1,
    )


@pytest.fixture
def question_without_options(questionnaire):
    return Question.objects.create(
        text='Are you a software developer?',
        questionnaire=questionnaire,
        question_type=QuestionType.single_choice,
        order=1,
        is_required=True,
    )


@pytest.fixture
def question(question_without_options):
    QuestionOption.objects.create(
        question=question_without_options,
        value='Yes',
        order=1,
    )
    QuestionOption.objects.create(
        question=question_without_options,
        value='No',
        order=1,
    )
    return question_without_options

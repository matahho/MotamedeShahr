import datetime

import pytest

from questionnaires.models import (
    Questionnaire,
    Question,
    QuestionnaireNode,
    QuestionType,
    QuestionOption,
    QuestionnaireSession,
    QuestionnaireSessionStatus,
)


@pytest.fixture
def questionnaire(category):
    return Questionnaire.objects.create(
        name='Laptop Questionnaire',
        category=category,
    )


@pytest.fixture
def question_without_options(questionnaire):
    return Question.objects.create(
        text='Are you a software developer?',
        questionnaire=questionnaire,
        question_type=QuestionType.single_choice,
    )


@pytest.fixture
def question(question_without_options):
    QuestionOption.objects.create(question=question_without_options, text='Yes')
    QuestionOption.objects.create(question=question_without_options, text='No')
    # Create a root node so sessions can start
    QuestionnaireNode.objects.create(
        questionnaire=question_without_options.questionnaire,
        question=question_without_options,
        parent=None,
    )
    return question_without_options


@pytest.fixture
def in_progress_questionnaire_session(questionnaire, user) -> QuestionnaireSession:
    return QuestionnaireSession.objects.create(
        user=user,
        questionnaire=questionnaire,
        uuid='65e02b17-008e-4132-beef-75c2f42f7b45',
        started_at=datetime.datetime(2026, 5, 1, 12, 0, 0),
        status=QuestionnaireSessionStatus.IN_PROGRESS,
    )


@pytest.fixture
def completed_questionnaire_session(in_progress_questionnaire_session) -> QuestionnaireSession:
    in_progress_questionnaire_session.status = QuestionnaireSessionStatus.COMPLETED
    in_progress_questionnaire_session.save()
    return in_progress_questionnaire_session

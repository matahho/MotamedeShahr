import json
import uuid

import pytest
from django.urls import reverse

from questionnaires.models import Answer, QuestionnaireSession, QuestionnaireSessionStatus


class TestQuestionnaireView:
    url_name = 'questionnaires:product-questionnaires'

    @pytest.mark.django_db()
    def test_questionnaireSessionDoesNotExists_tryToAnswerIt_404Retured(
        self, questionnaire, question, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.get(
            reverse(
                self.url_name,
                kwargs={'questionnaire_session_uuid': str(uuid.uuid4())},
            )
        )
        assert response.status_code == 404

    @pytest.mark.django_db()
    def test_inProgressSessionAndRootQuestionExists_getQuestionnaire_currentQuestionInContext(
        self, questionnaire, question, api_client_without_auth_header, in_progress_questionnaire_session
    ):
        response = api_client_without_auth_header.get(
            reverse(
                self.url_name,
                kwargs={'questionnaire_session_uuid': str(in_progress_questionnaire_session.uuid)},
            )
        )
        assert response.status_code == 200
        assert response.context.get('session') == in_progress_questionnaire_session
        assert response.context.get('question') == question
        assert list(response.context.get('options')) == list(question.options.order_by('id'))
        assert response.context.get('step_number') == 1
        assert response.context.get('has_history') is False
        assert response.context.get('category') == questionnaire.category

    # ── POST ──────────────────────────────────────────────────────

    @pytest.mark.django_db()
    def test_sessionDoesNotExist_submitAnswers_404Returned(self, api_client_without_auth_header):
        response = api_client_without_auth_header.post(
            reverse(self.url_name, kwargs={'questionnaire_session_uuid': str(uuid.uuid4())}),
            data=json.dumps({'question_id': 1, 'option_ids': []}),
            content_type='application/json',
        )
        assert response.status_code == 404

    @pytest.mark.django_db()
    def test_completedSession_submitAnswers_404Returned(self, questionnaire, api_client_without_auth_header):
        session = QuestionnaireSession.objects.create(
            questionnaire=questionnaire,
            status=QuestionnaireSessionStatus.COMPLETED,
        )
        response = api_client_without_auth_header.post(
            reverse(self.url_name, kwargs={'questionnaire_session_uuid': str(session.uuid)}),
            data=json.dumps({'question_id': 1, 'option_ids': []}),
            content_type='application/json',
        )
        assert response.status_code == 404

    @pytest.mark.django_db()
    def test_invalidJson_submitAnswers_400Returned(
        self, in_progress_questionnaire_session, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.post(
            reverse(self.url_name, kwargs={'questionnaire_session_uuid': str(in_progress_questionnaire_session.uuid)}),
            data='not valid json {{{',
            content_type='application/json',
        )
        assert response.status_code == 400
        body = response.json()
        assert body['status'] == 'error'
        assert body['error'] == 'Invalid JSON'

    @pytest.mark.django_db()
    def test_foreignQuestionId_submitAnswer_400Returned(
        self, in_progress_questionnaire_session, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.post(
            reverse(self.url_name, kwargs={'questionnaire_session_uuid': str(in_progress_questionnaire_session.uuid)}),
            data=json.dumps({'question_id': 99999, 'option_ids': [1]}),
            content_type='application/json',
        )
        assert response.status_code == 400
        assert Answer.objects.filter(session=in_progress_questionnaire_session).count() == 0

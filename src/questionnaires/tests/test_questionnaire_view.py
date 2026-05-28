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
    def test_questionnaireWithQuestion_tryToGetThem_allListedCorrectly(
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
        assert list(response.context.get('questions')) == [question]
        assert response.context.get('questions_count') == 1
        assert response.context.get('category') == questionnaire.category

    # ── POST ──────────────────────────────────────────────────────

    @pytest.mark.django_db()
    def test_sessionDoesNotExist_submitAnswers_404Returned(self, api_client_without_auth_header):
        response = api_client_without_auth_header.post(
            reverse(self.url_name, kwargs={'questionnaire_session_uuid': str(uuid.uuid4())}),
            data=json.dumps({'answers': []}),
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
            data=json.dumps({'answers': []}),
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
    def test_validAnswers_submitAnswers_sessionMarkedAsCompleted(
        self, question, in_progress_questionnaire_session, api_client_without_auth_header
    ):
        option = question.options.first()
        api_client_without_auth_header.post(
            reverse(self.url_name, kwargs={'questionnaire_session_uuid': str(in_progress_questionnaire_session.uuid)}),
            data=json.dumps({'answers': [{'question_id': question.id, 'option_ids': [option.id]}]}),
            content_type='application/json',
        )
        in_progress_questionnaire_session.refresh_from_db()
        assert in_progress_questionnaire_session.status == QuestionnaireSessionStatus.COMPLETED
        assert in_progress_questionnaire_session.completed_at is not None

    @pytest.mark.django_db()
    def test_validAnswers_submitAnswers_answersCreatedWithSelectedOptions(
        self, question, in_progress_questionnaire_session, api_client_without_auth_header
    ):
        option = question.options.first()
        api_client_without_auth_header.post(
            reverse(self.url_name, kwargs={'questionnaire_session_uuid': str(in_progress_questionnaire_session.uuid)}),
            data=json.dumps({'answers': [{'question_id': question.id, 'option_ids': [option.id]}]}),
            content_type='application/json',
        )
        answer = Answer.objects.get(session=in_progress_questionnaire_session, question=question)
        assert list(answer.selected_options.values_list('id', flat=True)) == [option.id]

    @pytest.mark.django_db()
    def test_validAnswers_submitAnswers_redirectUrlPointsToSessionResults(
        self, question, in_progress_questionnaire_session, api_client_without_auth_header
    ):
        option = question.options.first()
        response = api_client_without_auth_header.post(
            reverse(self.url_name, kwargs={'questionnaire_session_uuid': str(in_progress_questionnaire_session.uuid)}),
            data=json.dumps({'answers': [{'question_id': question.id, 'option_ids': [option.id]}]}),
            content_type='application/json',
        )
        assert response.status_code == 200
        body = response.json()
        assert body['status'] == 'ok'
        expected_url = reverse(
            'products:session-results',
            kwargs={'questionnaire_session_uuid': str(in_progress_questionnaire_session.uuid)},
        )
        assert body['redirect_url'] == expected_url

    @pytest.mark.django_db()
    def test_answersWithForeignQuestionIds_submitAnswers_foreignAnswersSkipped(
        self, in_progress_questionnaire_session, api_client_without_auth_header
    ):
        api_client_without_auth_header.post(
            reverse(self.url_name, kwargs={'questionnaire_session_uuid': str(in_progress_questionnaire_session.uuid)}),
            data=json.dumps({'answers': [{'question_id': 99999, 'option_ids': [1]}]}),
            content_type='application/json',
        )
        assert Answer.objects.filter(session=in_progress_questionnaire_session).count() == 0

    @pytest.mark.django_db()
    def test_emptyAnswersList_submitAnswers_sessionCompletedWithNoAnswers(
        self, in_progress_questionnaire_session, api_client_without_auth_header
    ):
        response = api_client_without_auth_header.post(
            reverse(self.url_name, kwargs={'questionnaire_session_uuid': str(in_progress_questionnaire_session.uuid)}),
            data=json.dumps({'answers': []}),
            content_type='application/json',
        )
        assert response.status_code == 200
        assert Answer.objects.filter(session=in_progress_questionnaire_session).count() == 0
        in_progress_questionnaire_session.refresh_from_db()
        assert in_progress_questionnaire_session.status == QuestionnaireSessionStatus.COMPLETED

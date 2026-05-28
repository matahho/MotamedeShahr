import pytest


class TestQuestionnaireView:
    @pytest.mark.django_db()
    def test_questionnaireSessionForCategoryExists_tryToAnswerThem_sessionWithAnswersSavedCorrectly(
        self, questionnaire, question
    ):
        pass
        # url = reverse(
        #     'questionnaires:product-questionnaires',
        #
        #
        # )
        # print(url)

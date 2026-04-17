import pytest

from accounts.models import User
from records.models import SearchHistory


class TestSearchHistoryModel:
    @pytest.mark.django_db()
    def test_noSearchHistoryExists_newCreated_listedCorrectlyBasedOnDatetime(self,user):
        SearchHistory.objects.create(
            user=user,
            search_phrase='test 1',
        )
        SearchHistory.objects.create(
            user=user,
            search_phrase='test 2',
        )

        sh = SearchHistory.objects.filter(
            user=user,
        )
        assert sh.count() == 2

import pytest
from model_bakery import baker


@pytest.fixture
def user():
    user = baker.make('accounts.User')

    return user

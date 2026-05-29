import pytest
from model_bakery import baker
from django.test import Client


@pytest.fixture
def user():
    user = baker.make('accounts.User')

    return user


@pytest.fixture
def api_client_without_auth_header(user):
    api_client = Client()
    return api_client


@pytest.fixture
def api_client_with_auth(user):
    client = Client()
    client.force_login(user)
    return client

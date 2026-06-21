from django.test import Client
from django.urls import reverse


def test_anonymousGetPage_setsCsrfCookie():
    client = Client(enforce_csrf_checks=True)

    response = client.get(reverse('about'))

    assert response.status_code == 200
    assert 'csrftoken' in response.cookies

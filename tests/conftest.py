import pytest
from django.contrib.auth.models import User
from rest_framework.test import APIClient

from donors.models import DonorProfile


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def make_user(db):
    def _make(username):
        return User.objects.create_user(username=username, password="Test@12345")
    return _make


@pytest.fixture
def make_donor(make_user):
    def _make(username, blood_group="O+", city="Pune", last_donated=None, is_available=True):
        user = make_user(username)
        DonorProfile.objects.create(
            user=user,
            blood_group=blood_group,
            city=city,
            phone="9876543210",
            last_donated=last_donated,
            is_available=is_available,
        )
        return user
    return _make
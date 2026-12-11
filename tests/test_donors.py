from datetime import date, timedelta

from donors.models import DonorProfile


def test_can_donate_when_never_donated():
    assert DonorProfile(last_donated=None).can_donate() is True


def test_cannot_donate_within_90_days():
    recent = date.today() - timedelta(days=10)
    assert DonorProfile(last_donated=recent).can_donate() is False


def test_can_donate_after_90_days():
    old = date.today() - timedelta(days=91)
    assert DonorProfile(last_donated=old).can_donate() is True


def test_register_user(api_client, db):
    response = api_client.post(
        "/api/auth/register/", {"username": "newuser", "password": "Pass@12345"}
    )
    assert response.status_code == 201


def test_register_rejects_short_password(api_client, db):
    response = api_client.post(
        "/api/auth/register/", {"username": "newuser", "password": "123"}
    )
    assert response.status_code == 400


def test_donor_search_filters_by_blood_group_and_city(api_client, make_donor):
    searcher = make_donor("searcher", blood_group="B+", city="Delhi")
    make_donor("donor1", blood_group="O+", city="Pune")
    make_donor("donor2", blood_group="A+", city="Pune")
    make_donor("donor3", blood_group="O+", city="Mumbai")

    api_client.force_authenticate(user=searcher)
    response = api_client.get("/api/donors/", {"blood_group": "O+", "city": "pune"})

    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["username"] == "donor1"


def test_invalid_phone_rejected(api_client, make_user):
    user = make_user("nophone")
    api_client.force_authenticate(user=user)
    response = api_client.post(
        "/api/donors/", {"blood_group": "O+", "city": "Pune", "phone": "123"}
    )
    assert response.status_code == 400


def test_future_last_donated_rejected(api_client, make_user):
    user = make_user("futuredonor")
    api_client.force_authenticate(user=user)
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    response = api_client.post(
        "/api/donors/",
        {"blood_group": "O+", "city": "Pune", "phone": "9876543210", "last_donated": tomorrow},
    )
    assert response.status_code == 400


def test_duplicate_donor_profile_rejected(api_client, make_donor):
    donor = make_donor("donor1")
    api_client.force_authenticate(user=donor)
    response = api_client.post(
        "/api/donors/", {"blood_group": "O+", "city": "Pune", "phone": "9876543210"}
    )
    assert response.status_code == 400
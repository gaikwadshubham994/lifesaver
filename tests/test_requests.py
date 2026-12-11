from datetime import date, timedelta

from requests_app.models import BloodRequest, DonorResponse


def make_request(requester, status="open"):
    return BloodRequest.objects.create(
        requester=requester, blood_group="O+", city="Pune", units=2, status=status
    )


def test_create_request_sets_requester_and_open_status(api_client, make_user):
    user = make_user("recipient")
    api_client.force_authenticate(user=user)
    response = api_client.post(
        "/api/requests/", {"blood_group": "O+", "city": "Pune", "units": 2, "urgency": "high"}
    )
    assert response.status_code == 201
    assert response.data["status"] == "open"
    assert response.data["requester"] == "recipient"


def test_units_out_of_range_rejected(api_client, make_user):
    user = make_user("recipient")
    api_client.force_authenticate(user=user)
    for units in (0, 11):
        response = api_client.post(
            "/api/requests/", {"blood_group": "O+", "city": "Pune", "units": units}
        )
        assert response.status_code == 400


def test_donor_can_respond(api_client, make_user, make_donor):
    recipient = make_user("recipient")
    donor = make_donor("donor1")
    blood_request = make_request(recipient)

    api_client.force_authenticate(user=donor)
    response = api_client.post(f"/api/requests/{blood_request.id}/respond/", {"message": "I can help"})

    assert response.status_code == 201
    assert DonorResponse.objects.count() == 1


def test_cannot_respond_to_own_request(api_client, make_donor):
    donor = make_donor("donor1")
    blood_request = make_request(donor)

    api_client.force_authenticate(user=donor)
    response = api_client.post(f"/api/requests/{blood_request.id}/respond/")

    assert response.status_code == 400


def test_duplicate_response_rejected(api_client, make_user, make_donor):
    recipient = make_user("recipient")
    donor = make_donor("donor1")
    blood_request = make_request(recipient)

    api_client.force_authenticate(user=donor)
    first = api_client.post(f"/api/requests/{blood_request.id}/respond/")
    second = api_client.post(f"/api/requests/{blood_request.id}/respond/")

    assert first.status_code == 201
    assert second.status_code == 400


def test_cannot_respond_to_closed_request(api_client, make_user, make_donor):
    recipient = make_user("recipient")
    donor = make_donor("donor1")
    blood_request = make_request(recipient, status="closed")

    api_client.force_authenticate(user=donor)
    response = api_client.post(f"/api/requests/{blood_request.id}/respond/")

    assert response.status_code == 400


def test_donor_within_90_days_cannot_respond(api_client, make_user, make_donor):
    recipient = make_user("recipient")
    donor = make_donor("donor1", last_donated=date.today() - timedelta(days=10))
    blood_request = make_request(recipient)

    api_client.force_authenticate(user=donor)
    response = api_client.post(f"/api/requests/{blood_request.id}/respond/")

    assert response.status_code == 400


def test_user_without_profile_cannot_respond(api_client, make_user):
    recipient = make_user("recipient")
    other = make_user("noprofile")
    blood_request = make_request(recipient)

    api_client.force_authenticate(user=other)
    response = api_client.post(f"/api/requests/{blood_request.id}/respond/")

    assert response.status_code == 400


def test_only_requester_can_close(api_client, make_user):
    recipient = make_user("recipient")
    stranger = make_user("stranger")
    blood_request = make_request(recipient)

    api_client.force_authenticate(user=stranger)
    assert api_client.patch(f"/api/requests/{blood_request.id}/close/").status_code == 403

    api_client.force_authenticate(user=recipient)
    response = api_client.patch(f"/api/requests/{blood_request.id}/close/")
    assert response.status_code == 200
    assert response.data["status"] == "closed"


def test_only_requester_can_see_responses(api_client, make_user, make_donor):
    recipient = make_user("recipient")
    donor = make_donor("donor1")
    blood_request = make_request(recipient)

    api_client.force_authenticate(user=donor)
    assert api_client.get(f"/api/requests/{blood_request.id}/responses/").status_code == 403

    api_client.force_authenticate(user=recipient)
    assert api_client.get(f"/api/requests/{blood_request.id}/responses/").status_code == 200
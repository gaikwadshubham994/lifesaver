from requests_app.models import BloodRequest

DONOR_PHONE = "9876543210"


def test_api_donor_list_hides_phone_from_others(api_client, make_donor):
    viewer = make_donor("viewer")
    make_donor("other")
    api_client.force_authenticate(user=viewer)

    response = api_client.get("/api/donors/")
    rows = {row["username"]: row for row in response.data}

    assert response.status_code == 200
    assert "phone" not in rows["other"]
    assert "last_donated" not in rows["other"]
    assert rows["viewer"]["phone"] == DONOR_PHONE


def test_api_responses_do_not_expose_donor_phone(api_client, make_user, make_donor):
    recipient = make_user("recipient")
    donor = make_donor("donor1")
    blood_request = BloodRequest.objects.create(
        requester=recipient, blood_group="O+", city="Pune", units=1
    )

    api_client.force_authenticate(user=donor)
    api_client.post(f"/api/requests/{blood_request.id}/respond/")

    api_client.force_authenticate(user=recipient)
    response = api_client.get(f"/api/requests/{blood_request.id}/responses/")

    assert response.status_code == 200
    assert DONOR_PHONE not in str(response.data)
from datetime import date, timedelta

from django.urls import reverse

from requests_app.models import BloodRequest, ContactRequest
from web.forms import DonorProfileForm

DONOR_PHONE = "9876543210"
REQUESTER_PHONE = "9123456789"


def test_find_donors_hides_phone(client, make_user, make_donor):
    viewer = make_user("viewer")
    make_donor("donor1")
    client.force_login(viewer)
    page = client.get(reverse("donor_search")).content.decode()
    assert "donor1" in page
    assert DONOR_PHONE not in page


def test_direct_request_phones_only_after_accept(client, make_user, make_donor):
    donor = make_donor("donor1")
    recipient = make_user("recipient")

    client.force_login(recipient)
    client.post(
        reverse("contact_request_create", args=[donor.donor_profile.pk]),
        {
            "units": 1,
            "urgency": "high",
            "contact_phone": REQUESTER_PHONE,
            "message": "Need blood",
        },
    )
    contact = ContactRequest.objects.get()
    assert DONOR_PHONE not in client.get(reverse("sent_requests")).content.decode()

    client.force_login(donor)
    assert REQUESTER_PHONE not in client.get(reverse("incoming_requests")).content.decode()
    client.post(reverse("contact_request_decide", args=[contact.pk]), {"action": "accept"})
    assert REQUESTER_PHONE in client.get(reverse("accepted")).content.decode()

    client.force_login(recipient)
    assert DONOR_PHONE in client.get(reverse("accepted")).content.decode()


def test_i_can_help_offer_flow(client, make_user, make_donor):
    requester = make_user("requester")
    donor = make_donor("donor1")
    blood_request = BloodRequest.objects.create(
        requester=requester,
        blood_group="O+",
        city="Pune",
        units=2,
        contact_phone=REQUESTER_PHONE,
        patient_age=30,
        patient_gender="M",
    )

    client.force_login(donor)
    client.post(reverse("request_respond", args=[blood_request.pk]), {"confirm": "yes"})
    contact = ContactRequest.objects.get()
    assert contact.initiated_by == "donor"

    client.force_login(requester)
    assert DONOR_PHONE not in client.get(reverse("incoming_requests")).content.decode()
    client.post(reverse("contact_request_decide", args=[contact.pk]), {"action": "accept"})
    assert DONOR_PHONE in client.get(reverse("accepted")).content.decode()

    client.force_login(donor)
    assert REQUESTER_PHONE in client.get(reverse("accepted")).content.decode()


def test_only_receiver_can_decide(client, make_user, make_donor):
    donor = make_donor("donor1")
    recipient = make_user("recipient")
    stranger = make_user("stranger")
    contact = ContactRequest.objects.create(
        requester=recipient,
        donor=donor,
        contact_phone=REQUESTER_PHONE,
        donor_phone=DONOR_PHONE,
    )

    for user in (recipient, stranger):
        client.force_login(user)
        response = client.post(
            reverse("contact_request_decide", args=[contact.pk]), {"action": "accept"}
        )
        assert response.status_code == 404


def test_cannot_offer_on_own_request(client, make_donor):
    donor = make_donor("donor1")
    blood_request = BloodRequest.objects.create(
        requester=donor,
        blood_group="O+",
        city="Pune",
        units=1,
        contact_phone=REQUESTER_PHONE,
    )
    client.force_login(donor)
    client.post(reverse("request_respond", args=[blood_request.pk]), {"confirm": "yes"})
    assert ContactRequest.objects.count() == 0


def test_non_donor_sees_become_donor_page(client, make_user):
    user = make_user("plainuser")
    client.force_login(user)
    page = client.get(reverse("profile")).content.decode()
    assert "not a donor yet" in page


def test_underage_donor_profile_rejected(db):
    dob = date.today() - timedelta(days=365 * 16)
    form = DonorProfileForm(
        data={
            "first_name": "Raj",
            "last_name": "Patil",
            "gender": "M",
            "date_of_birth": dob.isoformat(),
            "blood_group": "O+",
            "city": "Pune",
            "phone": DONOR_PHONE,
            "donated_before": "no",
            "is_available": "on",
        }
    )
    assert not form.is_valid()
    assert "date_of_birth" in form.errors
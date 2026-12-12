from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render
from django.utils import timezone

from requests_app.models import ContactRequest

CONNECTED_VISIBLE_DAYS = 7
_RELATED = ("requester", "donor", "donor__donor_profile", "blood_request")


def _expire_old_requests():
    ContactRequest.objects.filter(
        status="pending", expires_at__lt=timezone.now()
    ).update(status="expired")


def _render_network(request, tab):
    _expire_old_requests()
    user = request.user

    # Waiting for MY reply
    received = (
        ContactRequest.objects.filter(status="pending")
        .filter(
            Q(initiated_by="requester", donor=user)
            | Q(initiated_by="donor", requester=user)
        )
        .select_related(*_RELATED)
    )

    # I started these and they are not accepted yet
    sent = (
        ContactRequest.objects.filter(
            Q(initiated_by="requester", requester=user)
            | Q(initiated_by="donor", donor=user)
        )
        .exclude(status="accepted")
        .select_related(*_RELATED)
    )

    # Accepted by both sides. Phone numbers are shown only here.
    since = timezone.now() - timedelta(days=CONNECTED_VISIBLE_DAYS)
    connected = (
        ContactRequest.objects.filter(status="accepted", responded_at__gte=since)
        .filter(Q(requester=user) | Q(donor=user))
        .select_related(*_RELATED)
        .order_by("-responded_at")
    )

    return render(
        request,
        "web/network.html",
        {
            "tab": tab,
            "received": received,
            "sent": sent,
            "connected": connected,
            "received_count": received.count(),
            "sent_count": sent.count(),
            "connected_count": connected.count(),
            "days": CONNECTED_VISIBLE_DAYS,
        },
    )


@login_required
def network_received(request):
    return _render_network(request, "received")


@login_required
def network_sent(request):
    return _render_network(request, "sent")


@login_required
def network_connected(request):
    return _render_network(request, "connected")
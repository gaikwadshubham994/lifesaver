from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from donors.models import DonorProfile
from requests_app.models import BloodRequest, ContactRequest

from .forms import (
    BloodRequestForm,
    ContactRequestForm,
    DonorProfileForm,
    DonorSearchForm,
    RegisterForm,
)

ACCEPTED_VISIBLE_DAYS = 7


def _expire_old_requests():
    ContactRequest.objects.filter(
        status="pending", expires_at__lt=timezone.now()
    ).update(status="expired")


def home(request):
    open_requests = BloodRequest.objects.filter(status="open")
    context = {
        "donor_count": DonorProfile.objects.count(),
        "open_requests": open_requests.count(),
        "latest_requests": open_requests[:5],
    }
    return render(request, "web/home.html", context)


def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Welcome to LifeSaver!")
            return redirect("home")
    else:
        form = RegisterForm()
    return render(request, "web/register.html", {"form": form})


@login_required
def profile(request):
    donor_profile = DonorProfile.objects.filter(user=request.user).first()
    if donor_profile is None:
        return render(request, "web/become_donor.html")

    next_eligible = None
    if donor_profile.last_donated and not donor_profile.can_donate():
        next_eligible = donor_profile.last_donated + timedelta(days=90)

    return render(
        request,
        "web/profile_detail.html",
        {"donor_profile": donor_profile, "next_eligible": next_eligible},
    )


@login_required
def profile_edit(request):
    donor_profile = DonorProfile.objects.filter(user=request.user).first()
    initial_names = {
        "first_name": request.user.first_name,
        "last_name": request.user.last_name,
    }

    if request.method == "POST":
        form = DonorProfileForm(request.POST, instance=donor_profile, initial=initial_names)
        if form.is_valid():
            request.user.first_name = form.cleaned_data["first_name"]
            request.user.last_name = form.cleaned_data["last_name"]
            request.user.save(update_fields=["first_name", "last_name"])

            saved = form.save(commit=False)
            saved.user = request.user
            saved.save()
            messages.success(request, "Donor profile saved.")
            return redirect("profile")
    else:
        form = DonorProfileForm(instance=donor_profile, initial=initial_names)

    return render(
        request,
        "web/profile.html",
        {"form": form, "donor_profile": donor_profile},
    )


# ---------- Find Donors ----------

@login_required
def donor_search(request):
    form = DonorSearchForm(request.GET or None)
    cutoff = timezone.now().date() - timedelta(days=90)
    donors = (
        DonorProfile.objects.select_related("user")
        .filter(is_available=True)
        .filter(Q(last_donated__isnull=True) | Q(last_donated__lte=cutoff))
        .exclude(user=request.user)
        .order_by("user__first_name", "user__username")
    )

    if form.is_valid():
        blood_group = form.cleaned_data["blood_group"]
        city = form.cleaned_data["city"].strip()
        if blood_group:
            donors = donors.filter(blood_group=blood_group)
        if city:
            donors = donors.filter(city__iexact=city)

    page_obj = Paginator(donors, 12).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)

    return render(
        request,
        "web/donor_search.html",
        {"form": form, "page_obj": page_obj, "querystring": params.urlencode()},
    )


@login_required
def contact_request_create(request, pk):
    donor_profile = get_object_or_404(DonorProfile.objects.select_related("user"), pk=pk)

    _expire_old_requests()

    if donor_profile.user == request.user:
        messages.warning(request, "You cannot send a request to yourself.")
        return redirect("donor_search")

    if not donor_profile.is_available or not donor_profile.can_donate():
        messages.warning(request, "This donor is not available right now.")
        return redirect("donor_search")

    if ContactRequest.objects.filter(
        requester=request.user, donor=donor_profile.user, status="pending"
    ).exists():
        messages.warning(request, "You already have a pending request with this donor.")
        return redirect("sent_requests")

    since = timezone.now() - timedelta(hours=24)
    sent_today = ContactRequest.objects.filter(
        requester=request.user, initiated_by="requester", created_at__gte=since
    ).count()
    if sent_today >= 5:
        messages.warning(
            request, "Daily limit reached: you can contact up to 5 donors in 24 hours."
        )
        return redirect("donor_search")

    if request.method == "POST":
        form = ContactRequestForm(request.POST)
        if form.is_valid():
            contact = form.save(commit=False)
            contact.requester = request.user
            contact.donor = donor_profile.user
            contact.initiated_by = "requester"
            contact.donor_phone = donor_profile.phone
            contact.save()
            messages.success(
                request,
                "Request sent. Contact details are shared only after the donor accepts.",
            )
            return redirect("sent_requests")
    else:
        form = ContactRequestForm()

    return render(
        request,
        "web/contact_request_form.html",
        {"form": form, "donor_profile": donor_profile},
    )


# ---------- Blood Requests board ----------

@login_required
def request_list(request):
    blood_requests = BloodRequest.objects.select_related("requester").filter(
        status="open"
    )
    already_offered = set(
        ContactRequest.objects.filter(
            donor=request.user, blood_request__isnull=False
        ).values_list("blood_request_id", flat=True)
    )
    return render(
        request,
        "web/request_list.html",
        {"blood_requests": blood_requests, "already_offered": already_offered},
    )


@login_required
def request_create(request):
    if BloodRequest.objects.filter(requester=request.user, status="open").count() >= 3:
        messages.warning(
            request, "You already have 3 open requests. Close one before posting a new one."
        )
        return redirect("request_list")

    if request.method == "POST":
        form = BloodRequestForm(request.POST)
        if form.is_valid():
            blood_request = form.save(commit=False)
            blood_request.requester = request.user
            blood_request.save()
            messages.success(request, "Blood request posted.")
            return redirect("request_list")
    else:
        form = BloodRequestForm()
    return render(request, "web/request_form.html", {"form": form})


@login_required
@require_POST
def close_request(request, pk):
    blood_request = get_object_or_404(BloodRequest, pk=pk, requester=request.user)
    blood_request.status = "closed"
    blood_request.save()
    blood_request.offers.filter(status="pending").update(status="expired")
    messages.success(request, "Request closed.")
    return redirect("request_list")


@login_required
def request_respond(request, pk):
    """Donor clicks 'I can help'. This sends a pending offer, no phone is shown."""
    blood_request = get_object_or_404(BloodRequest, pk=pk)

    if blood_request.status != "open":
        messages.warning(request, "This request is closed.")
        return redirect("request_list")

    if blood_request.requester == request.user:
        messages.warning(request, "You cannot respond to your own request.")
        return redirect("request_list")

    if not blood_request.contact_phone:
        messages.warning(
            request, "This request has no contact number. Ask the requester to post a new one."
        )
        return redirect("request_list")

    donor_profile = DonorProfile.objects.filter(user=request.user).first()
    if donor_profile is None:
        messages.info(request, "To help, first become a donor.")
        return redirect("profile")

    if donor_profile.blood_group != blood_request.blood_group:
        messages.warning(
            request,
            f"Your blood group ({donor_profile.blood_group}) does not match "
            f"this request ({blood_request.blood_group}).",
        )
        return redirect("request_list")

    if not donor_profile.is_available:
        messages.warning(request, "Your donor profile is marked unavailable.")
        return redirect("request_list")

    if not donor_profile.can_donate():
        messages.warning(request, "You must wait 90 days between donations.")
        return redirect("request_list")

    if ContactRequest.objects.filter(blood_request=blood_request, donor=request.user).exists():
        messages.warning(request, "You have already offered to help on this request.")
        return redirect("sent_requests")

    if ContactRequest.objects.filter(
        requester=blood_request.requester, donor=request.user, status="pending"
    ).exists():
        messages.warning(request, "You already have a pending connection with this person.")
        return redirect("sent_requests")

    if request.method == "POST" and request.POST.get("confirm") == "yes":
        ContactRequest.objects.create(
            requester=blood_request.requester,
            donor=request.user,
            initiated_by="donor",
            blood_request=blood_request,
            units=blood_request.units,
            urgency=blood_request.urgency,
            contact_phone=blood_request.contact_phone,
            donor_phone=donor_profile.phone,
        )
        messages.success(
            request, "Offer sent. Contact details are shared only if the requester accepts."
        )
        return redirect("sent_requests")

    return render(
        request,
        "web/respond_confirm.html",
        {"blood_request": blood_request, "donor_profile": donor_profile},
    )


# ---------- Sent / Received / Accepted ----------

_RELATED = ("requester", "donor", "donor__donor_profile", "blood_request")


@login_required
def sent_requests(request):
    """Things I started that are not accepted yet."""
    _expire_old_requests()
    contact_requests = (
        ContactRequest.objects.filter(
            Q(initiated_by="requester", requester=request.user)
            | Q(initiated_by="donor", donor=request.user)
        )
        .exclude(status="accepted")
        .select_related(*_RELATED)
    )
    return render(
        request, "web/sent_requests.html", {"contact_requests": contact_requests}
    )


@login_required
def incoming_requests(request):
    """Pending things that were sent to me."""
    _expire_old_requests()
    contact_requests = ContactRequest.objects.filter(status="pending").filter(
        Q(initiated_by="requester", donor=request.user)
        | Q(initiated_by="donor", requester=request.user)
    ).select_related(*_RELATED)
    return render(
        request, "web/incoming_requests.html", {"contact_requests": contact_requests}
    )


@login_required
@require_POST
def contact_request_decide(request, pk):
    _expire_old_requests()
    contact = get_object_or_404(ContactRequest, pk=pk)

    # Only the person who RECEIVED it can accept or decline.
    if contact.receiver != request.user:
        raise Http404

    if contact.status != "pending":
        messages.warning(request, "This request is no longer pending.")
        return redirect("incoming_requests")

    action = request.POST.get("action")

    if action == "accept":
        if contact.initiated_by == "requester":
            donor_profile = DonorProfile.objects.filter(user=request.user).first()
            if (
                donor_profile is None
                or not donor_profile.is_available
                or not donor_profile.can_donate()
            ):
                messages.warning(request, "You are not available to donate right now.")
                return redirect("incoming_requests")
            contact.donor_phone = donor_profile.phone
        elif contact.blood_request and contact.blood_request.status != "open":
            messages.warning(request, "This blood request is already closed.")
            return redirect("incoming_requests")

        contact.status = "accepted"
        messages.success(
            request, "Accepted. You can now see each other's contact details."
        )
    elif action == "decline":
        contact.status = "declined"
        messages.info(request, "Declined.")
    else:
        return redirect("incoming_requests")

    contact.responded_at = timezone.now()
    contact.save()
    return redirect("accepted" if contact.status == "accepted" else "incoming_requests")


@login_required
def accepted_connections(request):
    """The only page where phone numbers are shown."""
    since = timezone.now() - timedelta(days=ACCEPTED_VISIBLE_DAYS)
    connections = (
        ContactRequest.objects.filter(status="accepted", responded_at__gte=since)
        .filter(Q(requester=request.user) | Q(donor=request.user))
        .select_related(*_RELATED)
        .order_by("-responded_at")
    )
    return render(
        request,
        "web/accepted.html",
        {"connections": connections, "days": ACCEPTED_VISIBLE_DAYS},
    )
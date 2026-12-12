from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from donors.models import DonorProfile
from requests_app.models import BloodRequest, ContactRequest, DonorResponse

from .forms import (
    BloodRequestForm,
    ContactRequestForm,
    DonorProfileForm,
    DonorSearchForm,
    RegisterForm,
)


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
        messages.info(request, "Create your donor profile first.")
        return redirect("profile_edit")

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

    if request.method == "POST":
        form = DonorProfileForm(request.POST, instance=donor_profile)
        if form.is_valid():
            saved = form.save(commit=False)
            saved.user = request.user
            saved.save()
            messages.success(request, "Donor profile saved.")
            return redirect("profile")
    else:
        form = DonorProfileForm(instance=donor_profile)

    return render(
        request,
        "web/profile.html",
        {"form": form, "donor_profile": donor_profile},
    )


@login_required
def donor_search(request):
    form = DonorSearchForm(request.GET or None)
    donors = (
        DonorProfile.objects.select_related("user")
        .filter(is_available=True)
        .exclude(user=request.user)
    )

    if form.is_valid():
        blood_group = form.cleaned_data["blood_group"]
        city = form.cleaned_data["city"].strip()
        if blood_group:
            donors = donors.filter(blood_group=blood_group)
        if city:
            donors = donors.filter(city__iexact=city)

    eligible_donors = [d for d in donors if d.can_donate()]

    return render(
        request,
        "web/donor_search.html",
        {"form": form, "donors": eligible_donors},
    )


@login_required
def request_list(request):
    blood_requests = BloodRequest.objects.select_related("requester").filter(
        status="open"
    )
    return render(request, "web/request_list.html", {"blood_requests": blood_requests})


@login_required
def request_create(request):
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
def request_respond(request, pk):
    blood_request = get_object_or_404(BloodRequest, pk=pk)

    if blood_request.status != "open":
        messages.warning(request, "This request is closed.")
        return redirect("request_list")

    if blood_request.requester == request.user:
        messages.warning(request, "You cannot respond to your own request.")
        return redirect("request_list")

    donor_profile = DonorProfile.objects.filter(user=request.user).first()
    if donor_profile is None:
        messages.info(request, "Create your donor profile first.")
        return redirect("profile_edit")

    if not donor_profile.is_available:
        messages.warning(request, "Your donor profile is marked unavailable.")
        return redirect("request_list")

    if not donor_profile.can_donate():
        messages.warning(request, "You must wait 90 days between donations.")
        return redirect("request_list")

    if DonorResponse.objects.filter(request=blood_request, donor=request.user).exists():
        messages.warning(request, "You have already responded to this request.")
        return redirect("request_list")

    if request.method == "POST" and request.POST.get("confirm") == "yes":
        DonorResponse.objects.create(request=blood_request, donor=request.user)
        messages.success(
            request, "Thank you! The requester can now see your contact details."
        )
        return redirect("request_list")

    return render(
        request,
        "web/respond_confirm.html",
        {"blood_request": blood_request, "donor_profile": donor_profile},
    )


@login_required
def contact_request_create(request, pk):
    donor_profile = get_object_or_404(DonorProfile.objects.select_related("user"), pk=pk)

    # Housekeeping: mark pending requests older than 48 hours as expired
    ContactRequest.objects.filter(
        status="pending", expires_at__lt=timezone.now()
    ).update(status="expired")

    if donor_profile.user == request.user:
        messages.warning(request, "You cannot send a request to yourself.")
        return redirect("donor_search")

    if not donor_profile.is_available or not donor_profile.can_donate():
        messages.warning(request, "This donor is not available right now.")
        return redirect("donor_search")

    if ContactRequest.objects.filter(
        requester=request.user, donor=donor_profile.user, status="pending"
    ).exists():
        messages.warning(request, "You already have a pending request to this donor.")
        return redirect("donor_search")

    since = timezone.now() - timedelta(hours=24)
    sent_today = ContactRequest.objects.filter(
        requester=request.user, created_at__gte=since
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
            contact.save()
            messages.success(
                request,
                "Request sent. The donor's contact is shared only after they accept.",
            )
            return redirect("donor_search")
    else:
        form = ContactRequestForm()

    return render(
        request,
        "web/contact_request_form.html",
        {"form": form, "donor_profile": donor_profile},
    )
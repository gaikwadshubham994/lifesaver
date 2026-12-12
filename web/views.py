from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from donors.models import DonorProfile
from requests_app.models import BloodRequest

from .forms import DonorProfileForm, RegisterForm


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
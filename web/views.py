from django.contrib import messages
from django.contrib.auth import login
from django.shortcuts import redirect, render

from donors.models import DonorProfile
from requests_app.models import BloodRequest

from .forms import RegisterForm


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
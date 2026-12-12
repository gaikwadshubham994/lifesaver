from django.contrib.auth import views as auth_views
from django.urls import path

from . import network_views, views
from .forms import LoginForm

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="web/login.html", authentication_form=LoginForm
        ),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("profile/", views.profile, name="profile"),
    path("profile/edit/", views.profile_edit, name="profile_edit"),
    path("donors/", views.donor_search, name="donor_search"),
    path(
        "donors/<int:pk>/request/",
        views.contact_request_create,
        name="contact_request_create",
    ),
    path("requests/", views.request_list, name="request_list"),
    path("requests/new/", views.request_create, name="request_create"),
    path("requests/<int:pk>/close/", views.close_request, name="close_request"),
    path("requests/<int:pk>/respond/", views.request_respond, name="request_respond"),
    path(
        "requests/contact/<int:pk>/decide/",
        views.contact_request_decide,
        name="contact_request_decide",
    ),
    # My Network (3 tabs). The old names are kept so existing links and redirects work.
    path("network/", network_views.network_received, name="network"),
    path("network/received/", network_views.network_received, name="incoming_requests"),
    path("network/sent/", network_views.network_sent, name="sent_requests"),
    path("network/connected/", network_views.network_connected, name="accepted"),
]
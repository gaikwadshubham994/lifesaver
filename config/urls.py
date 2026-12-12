from django.contrib import admin
from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token

from donors.views import RegisterView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/register/", RegisterView.as_view()),
    path("api/auth/login/", obtain_auth_token),
    path("api/donors/", include("donors.urls")),
    path("api/requests/", include("requests_app.urls")),
    path("api-auth/", include("rest_framework.urls")),
    path("", include("web.urls")),
]
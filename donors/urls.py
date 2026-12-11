from django.urls import path

from .views import DonorListCreateView, MyProfileView

urlpatterns = [
    path("", DonorListCreateView.as_view()),
    path("me/", MyProfileView.as_view()),
]
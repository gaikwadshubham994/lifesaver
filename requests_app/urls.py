from django.urls import path

from .views import (
    BloodRequestListCreateView,
    CloseRequestView,
    RequestResponsesView,
    RespondView,
)

urlpatterns = [
    path("", BloodRequestListCreateView.as_view()),
    path("<int:pk>/close/", CloseRequestView.as_view()),
    path("<int:pk>/respond/", RespondView.as_view()),
    path("<int:pk>/responses/", RequestResponsesView.as_view()),
]
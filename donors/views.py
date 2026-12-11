from django.http import Http404
from rest_framework import generics, permissions
from rest_framework.exceptions import ValidationError

from .filters import DonorProfileFilter
from .models import DonorProfile
from .serializers import DonorProfileSerializer, RegisterSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class DonorListCreateView(generics.ListCreateAPIView):
    queryset = DonorProfile.objects.select_related("user")
    serializer_class = DonorProfileSerializer
    filterset_class = DonorProfileFilter

    def perform_create(self, serializer):
        if DonorProfile.objects.filter(user=self.request.user).exists():
            raise ValidationError("You already have a donor profile.")
        serializer.save(user=self.request.user)


class MyProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = DonorProfileSerializer

    def get_object(self):
        try:
            return DonorProfile.objects.get(user=self.request.user)
        except DonorProfile.DoesNotExist:
            raise Http404("You have not created a donor profile yet.")
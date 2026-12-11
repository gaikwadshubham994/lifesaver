from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from donors.models import DonorProfile

from .filters import BloodRequestFilter
from .models import BloodRequest, DonorResponse
from .serializers import BloodRequestSerializer, DonorResponseSerializer


class BloodRequestListCreateView(generics.ListCreateAPIView):
    queryset = BloodRequest.objects.select_related("requester")
    serializer_class = BloodRequestSerializer
    filterset_class = BloodRequestFilter

    def perform_create(self, serializer):
        serializer.save(requester=self.request.user)


class CloseRequestView(APIView):
    def patch(self, request, pk):
        blood_request = get_object_or_404(BloodRequest, pk=pk)
        if blood_request.requester != request.user:
            raise PermissionDenied("Only the requester can close this request.")
        blood_request.status = "closed"
        blood_request.save()
        return Response(BloodRequestSerializer(blood_request).data)


class RespondView(APIView):
    def post(self, request, pk):
        blood_request = get_object_or_404(BloodRequest, pk=pk)

        if blood_request.status != "open":
            raise ValidationError("This request is closed.")
        if blood_request.requester == request.user:
            raise ValidationError("You cannot respond to your own request.")

        try:
            profile = request.user.donor_profile
        except DonorProfile.DoesNotExist:
            raise ValidationError("Create a donor profile first.")

        if not profile.is_available:
            raise ValidationError("Your donor profile is marked unavailable.")
        if not profile.can_donate():
            raise ValidationError("You must wait 90 days between donations.")
        if DonorResponse.objects.filter(request=blood_request, donor=request.user).exists():
            raise ValidationError("You have already responded to this request.")

        message = str(request.data.get("message", ""))[:300]
        response = DonorResponse.objects.create(
            request=blood_request, donor=request.user, message=message
        )
        return Response(DonorResponseSerializer(response).data, status=status.HTTP_201_CREATED)


class RequestResponsesView(generics.ListAPIView):
    serializer_class = DonorResponseSerializer

    def get_queryset(self):
        blood_request = get_object_or_404(BloodRequest, pk=self.kwargs["pk"])
        if blood_request.requester != self.request.user:
            raise PermissionDenied("Only the requester can see responses.")
        return blood_request.responses.select_related("donor__donor_profile")
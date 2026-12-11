from rest_framework import serializers

from .models import BloodRequest, DonorResponse


class BloodRequestSerializer(serializers.ModelSerializer):
    requester = serializers.CharField(source="requester.username", read_only=True)
    response_count = serializers.IntegerField(source="responses.count", read_only=True)

    class Meta:
        model = BloodRequest
        fields = (
            "id", "requester", "blood_group", "city", "units",
            "urgency", "status", "created_at", "response_count",
        )
        read_only_fields = ("status", "created_at")

    def validate_units(self, value):
        if not 1 <= value <= 10:
            raise serializers.ValidationError("Units must be between 1 and 10.")
        return value


class DonorResponseSerializer(serializers.ModelSerializer):
    donor = serializers.CharField(source="donor.username", read_only=True)
    donor_phone = serializers.CharField(source="donor.donor_profile.phone", read_only=True)

    class Meta:
        model = DonorResponse
        fields = ("id", "donor", "donor_phone", "message", "created_at")
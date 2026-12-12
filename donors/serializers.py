import re
from datetime import date

from django.contrib.auth.models import User
from rest_framework import serializers

from .models import DonorProfile

# Shown only to the profile owner, never to other users.
PRIVATE_FIELDS = ("phone", "date_of_birth", "last_donated")


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ("id", "username", "first_name", "last_name", "email", "password")

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class DonorProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)
    full_name = serializers.ReadOnlyField()
    age = serializers.ReadOnlyField()
    can_donate = serializers.SerializerMethodField()

    class Meta:
        model = DonorProfile
        fields = (
            "id", "username", "full_name", "gender", "age", "blood_group",
            "city", "phone", "date_of_birth", "last_donated",
            "is_available", "can_donate",
        )

    def get_can_donate(self, obj):
        return obj.can_donate()

    def validate_phone(self, value):
        if not re.fullmatch(r"\d{10}", value):
            raise serializers.ValidationError("Phone must be exactly 10 digits.")
        return value

    def validate_last_donated(self, value):
        if value and value > date.today():
            raise serializers.ValidationError("Last donated date cannot be in the future.")
        return value

    def validate_date_of_birth(self, value):
        if value is None:
            return value
        today = date.today()
        age = today.year - value.year - ((today.month, today.day) < (value.month, value.day))
        if age < 18 or age > 65:
            raise serializers.ValidationError("Donor age must be between 18 and 65.")
        return value

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        if request is None or request.user != instance.user:
            for field in PRIVATE_FIELDS:
                data.pop(field, None)
        return data
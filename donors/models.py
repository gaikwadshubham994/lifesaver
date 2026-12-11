from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone


class DonorProfile(models.Model):
    BLOOD_GROUPS = [
        ("A+", "A+"), ("A-", "A-"),
        ("B+", "B+"), ("B-", "B-"),
        ("AB+", "AB+"), ("AB-", "AB-"),
        ("O+", "O+"), ("O-", "O-"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="donor_profile"
    )
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUPS)
    city = models.CharField(max_length=100)
    phone = models.CharField(max_length=10)
    last_donated = models.DateField(null=True, blank=True)
    is_available = models.BooleanField(default=True)

    def can_donate(self):
        """Donor can donate if never donated, or 90+ days passed since last donation."""
        if not self.last_donated:
            return True
        return timezone.now().date() - self.last_donated >= timedelta(days=90)

    def __str__(self):
        return f"{self.user.username} ({self.blood_group}, {self.city})"
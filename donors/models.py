from datetime import date, timedelta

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
    GENDERS = [("M", "Male"), ("F", "Female"), ("O", "Other")]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="donor_profile"
    )
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUPS)
    city = models.CharField(max_length=100)
    phone = models.CharField(max_length=10)
    gender = models.CharField(max_length=1, choices=GENDERS, blank=True, default="")
    date_of_birth = models.DateField(null=True, blank=True)
    last_donated = models.DateField(null=True, blank=True)
    is_available = models.BooleanField(default=True)

    @property
    def age(self):
        if not self.date_of_birth:
            return None
        today = date.today()
        years = today.year - self.date_of_birth.year
        if (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day):
            years -= 1
        return years

    @property
    def full_name(self):
        name = f"{self.user.first_name} {self.user.last_name}".strip()
        return name or self.user.username

    def can_donate(self):
        """Donor can donate if never donated, or 90+ days passed since last donation."""
        if not self.last_donated:
            return True
        return timezone.now().date() - self.last_donated >= timedelta(days=90)

    def __str__(self):
        return f"{self.user.username} ({self.blood_group}, {self.city})"
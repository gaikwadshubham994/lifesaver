from django.conf import settings
from django.db import models

from donors.models import DonorProfile


class BloodRequest(models.Model):
    URGENCY = [("low", "Low"), ("medium", "Medium"), ("high", "High")]
    STATUS = [("open", "Open"), ("closed", "Closed")]

    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="blood_requests"
    )
    blood_group = models.CharField(max_length=3, choices=DonorProfile.BLOOD_GROUPS)
    city = models.CharField(max_length=100)
    units = models.PositiveIntegerField(default=1)
    urgency = models.CharField(max_length=10, choices=URGENCY, default="medium")
    status = models.CharField(max_length=10, choices=STATUS, default="open")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.blood_group} needed in {self.city} ({self.status})"


class DonorResponse(models.Model):
    request = models.ForeignKey(
        BloodRequest, on_delete=models.CASCADE, related_name="responses"
    )
    donor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="responses"
    )
    message = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["request", "donor"], name="unique_response_per_donor"
            )
        ]

    def __str__(self):
        return f"{self.donor.username} -> request {self.request_id}"
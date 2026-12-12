from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone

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


class ContactRequest(models.Model):
    """A recipient asks one specific donor for help. Contact details are shared
    only after the donor accepts."""

    URGENCY = BloodRequest.URGENCY
    STATUS = [
        ("pending", "Pending"),
        ("accepted", "Accepted"),
        ("declined", "Declined"),
        ("expired", "Expired"),
    ]

    requester = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_contact_requests",
    )
    donor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="received_contact_requests",
    )
    units = models.PositiveIntegerField(default=1)
    urgency = models.CharField(max_length=10, choices=URGENCY, default="medium")
    message = models.CharField(max_length=300, blank=True)
    status = models.CharField(max_length=10, choices=STATUS, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(editable=False)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["requester", "donor"],
                condition=models.Q(status="pending"),
                name="one_pending_request_per_donor",
            )
        ]

    def save(self, *args, **kwargs):
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(hours=48)
        super().save(*args, **kwargs)

    @property
    def is_expired(self):
        return self.status == "pending" and timezone.now() > self.expires_at

    def __str__(self):
        return f"{self.requester.username} -> {self.donor.username} ({self.status})"
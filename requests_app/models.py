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

    # Requester's phone. Hidden from everyone until the request is accepted.
    contact_phone = models.CharField(max_length=10, blank=True, default="")
    patient_age = models.PositiveSmallIntegerField(null=True, blank=True)
    patient_gender = models.CharField(
        max_length=1, choices=DonorProfile.GENDERS, blank=True, default=""
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.blood_group} needed in {self.city} ({self.status})"


class DonorResponse(models.Model):
    """Old model. Not used any more, kept so existing data and migrations stay valid."""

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
    """One connection between a person who needs blood (requester) and a donor.

    Two ways it starts:
    - initiated_by="requester": recipient picks a donor in Find Donors.
    - initiated_by="donor": donor clicks "I can help" on a public BloodRequest.
    The other person must accept. Phone numbers are shown only after accept.
    """

    URGENCY = BloodRequest.URGENCY
    STATUS = [
        ("pending", "Pending"),
        ("accepted", "Accepted"),
        ("declined", "Declined"),
        ("expired", "Expired"),
    ]
    INITIATORS = [("requester", "Requester"), ("donor", "Donor")]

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
    initiated_by = models.CharField(
        max_length=10, choices=INITIATORS, default="requester"
    )
    blood_request = models.ForeignKey(
        BloodRequest,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="offers",
    )
    units = models.PositiveIntegerField(default=1)
    urgency = models.CharField(max_length=10, choices=URGENCY, default="medium")
    message = models.CharField(max_length=300, blank=True)

    # contact_phone is the REQUESTER's phone. donor_phone is the donor's phone.
    contact_phone = models.CharField(max_length=10, blank=True, default="")
    donor_phone = models.CharField(max_length=10, blank=True, default="")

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
    def sender(self):
        return self.requester if self.initiated_by == "requester" else self.donor

    @property
    def receiver(self):
        return self.donor if self.initiated_by == "requester" else self.requester

    def other_party(self, user):
        return self.donor if user == self.requester else self.requester

    @property
    def is_expired(self):
        return self.status == "pending" and timezone.now() > self.expires_at

    def __str__(self):
        return f"{self.requester.username} <-> {self.donor.username} ({self.status})"
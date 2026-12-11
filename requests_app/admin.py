from django.contrib import admin

from .models import BloodRequest, DonorResponse


@admin.register(BloodRequest)
class BloodRequestAdmin(admin.ModelAdmin):
    list_display = ("requester", "blood_group", "city", "units", "urgency", "status", "created_at")
    list_filter = ("blood_group", "city", "urgency", "status")
    search_fields = ("requester__username", "city")


@admin.register(DonorResponse)
class DonorResponseAdmin(admin.ModelAdmin):
    list_display = ("request", "donor", "created_at")
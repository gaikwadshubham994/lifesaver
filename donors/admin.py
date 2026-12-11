from django.contrib import admin

from .models import DonorProfile


@admin.register(DonorProfile)
class DonorProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "blood_group", "city", "phone", "last_donated", "is_available")
    list_filter = ("blood_group", "city", "is_available")
    search_fields = ("user__username", "city", "phone")
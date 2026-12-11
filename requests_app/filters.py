import django_filters

from .models import BloodRequest


class BloodRequestFilter(django_filters.FilterSet):
    city = django_filters.CharFilter(field_name="city", lookup_expr="iexact")

    class Meta:
        model = BloodRequest
        fields = ["blood_group", "city", "status", "urgency"]
import django_filters

from .models import DonorProfile


class DonorProfileFilter(django_filters.FilterSet):
    city = django_filters.CharFilter(field_name="city", lookup_expr="iexact")

    class Meta:
        model = DonorProfile
        fields = ["blood_group", "city", "is_available"]
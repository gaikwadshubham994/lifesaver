import re
from datetime import date

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from donors.models import DonorProfile

from requests_app.models import BloodRequest, ContactRequest


class StyledFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, (forms.CheckboxInput, forms.RadioSelect)):
                field.widget.attrs["class"] = "form-check-input"
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs["class"] = "form-select"
            else:
                field.widget.attrs["class"] = "form-control"


class RegisterForm(StyledFormMixin, UserCreationForm):
    email = forms.EmailField(required=False)

    class Meta:
        model = User
        fields = ("username", "email")


class LoginForm(StyledFormMixin, AuthenticationForm):
    pass


class DonorProfileForm(StyledFormMixin, forms.ModelForm):
    donated_before = forms.ChoiceField(
        label="Have you donated blood before?",
        choices=[
            ("no", "No, this is my first time"),
            ("yes", "Yes, I have donated before"),
        ],
        widget=forms.RadioSelect,
    )

    field_order = [
        "blood_group", "city", "phone",
        "donated_before", "last_donated", "is_available",
    ]

    class Meta:
        model = DonorProfile
        fields = ("blood_group", "city", "phone", "last_donated", "is_available")
        widgets = {"last_donated": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["last_donated"].label = "Date of last donation"
        self.fields["last_donated"].required = False
        if self.instance and self.instance.pk:
            self.initial["donated_before"] = "yes" if self.instance.last_donated else "no"

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        if not re.fullmatch(r"\d{10}", phone):
            raise forms.ValidationError("Phone must be exactly 10 digits.")
        return phone

    def clean_last_donated(self):
        value = self.cleaned_data.get("last_donated")
        if value and value > date.today():
            raise forms.ValidationError("Last donated date cannot be in the future.")
        return value

    def clean(self):
        cleaned = super().clean()
        donated_before = cleaned.get("donated_before")
        if donated_before == "yes" and not cleaned.get("last_donated"):
            self.add_error("last_donated", "Please enter the date of your last donation.")
        if donated_before == "no":
            cleaned["last_donated"] = None
        return cleaned

    

class DonorSearchForm(StyledFormMixin, forms.Form):
    blood_group = forms.ChoiceField(
        required=False,
        choices=[("", "Any blood group")] + DonorProfile.BLOOD_GROUPS,
    )
    city = forms.CharField(
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={"placeholder": "City, e.g. Pune"}),
    )

    

class BloodRequestForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = BloodRequest
        fields = ("blood_group", "city", "units", "urgency")

    def clean_units(self):
        units = self.cleaned_data["units"]
        if not 1 <= units <= 10:
            raise forms.ValidationError("Units must be between 1 and 10.")
        return units


    

class ContactRequestForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = ContactRequest
        fields = ("units", "urgency", "message")
        widgets = {
            "message": forms.Textarea(
                attrs={"rows": 3, "placeholder": "Short note, e.g. hospital name and area"}
            )
        }

    def clean_units(self):
        units = self.cleaned_data["units"]
        if not 1 <= units <= 10:
            raise forms.ValidationError("Units must be between 1 and 10.")
        return units

    def clean_message(self):
        message = self.cleaned_data.get("message", "").strip()
        if re.search(r"\d{10}", re.sub(r"[\s\-]", "", message)):
            raise forms.ValidationError(
                "Please don't write phone numbers here. Numbers are shared "
                "automatically after the donor accepts."
            )
        return message
import re
from datetime import date

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from donors.models import DonorProfile
from requests_app.models import BloodRequest, ContactRequest


def _validate_phone(value):
    value = value.strip()
    if not re.fullmatch(r"\d{10}", value):
        raise forms.ValidationError("Phone must be exactly 10 digits.")
    return value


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
        fields = ("username", "first_name", "last_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True
        self.fields["last_name"].label = "Surname"


class LoginForm(StyledFormMixin, AuthenticationForm):
    pass


class DonorProfileForm(StyledFormMixin, forms.ModelForm):
    first_name = forms.CharField(max_length=150, label="First name")
    last_name = forms.CharField(max_length=150, label="Surname")
    donated_before = forms.ChoiceField(
        label="Have you donated blood before?",
        choices=[
            ("no", "No, this is my first time"),
            ("yes", "Yes, I have donated before"),
        ],
        widget=forms.RadioSelect,
    )

    field_order = [
        "first_name", "last_name", "gender", "date_of_birth",
        "blood_group", "city", "phone",
        "donated_before", "last_donated", "is_available",
    ]

    class Meta:
        model = DonorProfile
        fields = (
            "gender", "date_of_birth", "blood_group", "city",
            "phone", "last_donated", "is_available",
        )
        widgets = {
            "last_donated": forms.DateInput(attrs={"type": "date"}),
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["gender"].required = True
        self.fields["date_of_birth"].required = True
        self.fields["last_donated"].label = "Date of last donation"
        self.fields["last_donated"].required = False
        if self.instance and self.instance.pk:
            self.initial["donated_before"] = "yes" if self.instance.last_donated else "no"

    def clean_date_of_birth(self):
        dob = self.cleaned_data["date_of_birth"]
        today = date.today()
        if dob > today:
            raise forms.ValidationError("Date of birth cannot be in the future.")
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        if age < 18:
            raise forms.ValidationError("You must be at least 18 years old to donate blood.")
        if age > 65:
            raise forms.ValidationError("Blood donors must be 65 years old or younger.")
        return dob

    def clean_phone(self):
        return _validate_phone(self.cleaned_data["phone"])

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
        fields = (
            "blood_group", "city", "units", "urgency",
            "patient_gender", "patient_age", "contact_phone",
        )
        widgets = {
            "contact_phone": forms.TextInput(attrs={"placeholder": "10 digit mobile number"}),
        }
        labels = {
            "patient_gender": "Patient gender",
            "patient_age": "Patient age",
            "contact_phone": "Your phone number (shared only after you accept a donor)",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["patient_gender"].required = True
        self.fields["patient_age"].required = True
        self.fields["contact_phone"].required = True

    def clean_units(self):
        units = self.cleaned_data["units"]
        if not 1 <= units <= 10:
            raise forms.ValidationError("Units must be between 1 and 10.")
        return units

    def clean_patient_age(self):
        age = self.cleaned_data["patient_age"]
        if not 0 <= age <= 120:
            raise forms.ValidationError("Enter a valid age.")
        return age

    def clean_contact_phone(self):
        return _validate_phone(self.cleaned_data["contact_phone"])


class ContactRequestForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = ContactRequest
        fields = ("units", "urgency", "contact_phone", "message")
        widgets = {
            "message": forms.Textarea(
                attrs={"rows": 3, "placeholder": "Short note, e.g. hospital name and area"}
            ),
            "contact_phone": forms.TextInput(attrs={"placeholder": "10 digit mobile number"}),
        }
        labels = {
            "contact_phone": "Your phone number (shared only after the donor accepts)",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["contact_phone"].required = True

    def clean_units(self):
        units = self.cleaned_data["units"]
        if not 1 <= units <= 10:
            raise forms.ValidationError("Units must be between 1 and 10.")
        return units

    def clean_contact_phone(self):
        return _validate_phone(self.cleaned_data["contact_phone"])

    def clean_message(self):
        message = self.cleaned_data.get("message", "").strip()
        if re.search(r"\d{10}", re.sub(r"[\s\-]", "", message)):
            raise forms.ValidationError(
                "Please don't write phone numbers here. Numbers are shared "
                "automatically after the donor accepts."
            )
        return message
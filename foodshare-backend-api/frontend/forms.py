
from django import forms
from django.contrib.auth import get_user_model
from backend.accounts.models import UserProfile
from .models import Allocation

User = get_user_model()


class AllocationForm(forms.ModelForm):
    scheduled_collection = forms.DateTimeField(
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(
            attrs={"type": "datetime-local"},
            format="%Y-%m-%dT%H:%M",
        ),
    )

    class Meta:
        model = Allocation
        fields = [
            "donor",
            "receiver",
            "food_item",
            "quantity_kg",
            "pickup_location",
            "scheduled_collection",
            "notes",
        ]
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 4}),
            "quantity_kg": forms.NumberInput(attrs={"min": "0.01", "step": "0.01"}),
        }

    def clean(self):
        cleaned_data = super().clean()
        donor = cleaned_data.get("donor")
        receiver = cleaned_data.get("receiver")
        quantity = cleaned_data.get("quantity_kg")

        if donor and receiver and donor == receiver:
            raise forms.ValidationError("Donor and receiver must be different organizations.")

        if quantity is not None and quantity <= 0:
            self.add_error("quantity_kg", "Quantity must be greater than zero.")

        return cleaned_data


class AllocationOverrideForm(AllocationForm):
    class Meta(AllocationForm.Meta):
        fields = AllocationForm.Meta.fields + ["override_reason"]

    def clean_override_reason(self):
        reason = self.cleaned_data.get("override_reason", "").strip()
        if not reason:
            raise forms.ValidationError("Please provide a reason for this override.")
        return reason


from .models import PlatformSettings


class PlatformSettingsForm(forms.ModelForm):
    class Meta:
        model = PlatformSettings
        fields = [
            "platform_name",
            "support_email",
            "timezone_name",
            "maintenance_mode",
        ]
        widgets = {
            "platform_name": forms.TextInput(attrs={"class": "fs-input"}),
            "support_email": forms.EmailInput(attrs={"class": "fs-input"}),
            "timezone_name": forms.TextInput(attrs={"class": "fs-input"}),
            "maintenance_mode": forms.CheckboxInput(),
        }


class UserCreateForm(forms.Form):
    email = forms.EmailField(max_length=150)
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    role = forms.ChoiceField(choices=UserProfile.ROLE_CHOICES)
    phone = forms.CharField(max_length=20, required=False)
    address = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), required=False)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email


class UserEditForm(forms.Form):
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(max_length=150)
    role = forms.ChoiceField(choices=UserProfile.ROLE_CHOICES)
    phone = forms.CharField(max_length=20, required=False)
    address = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), required=False)

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        duplicate = User.objects.filter(email__iexact=email).exclude(pk=self.user.pk)
        if duplicate.exists() or User.objects.filter(username__iexact=email).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

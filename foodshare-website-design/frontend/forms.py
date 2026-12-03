
from django import forms
from .models import Allocation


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

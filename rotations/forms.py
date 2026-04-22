from django import forms
from django.forms import inlineformset_factory

from .models import StandbyRotationEntry, StandbyRotationWeek


class StandbyRotationWeekForm(forms.ModelForm):
    class Meta:
        model = StandbyRotationWeek
        fields = ["title", "start_date", "end_date", "is_active", "notes"]
        widgets = {
            "title": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Week title"}
            ),
            "start_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "end_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "notes": forms.Textarea(
                attrs={"class": "form-control", "rows": 4, "placeholder": "Optional notes for the week"}
            ),
        }


class StandbyRotationEntryForm(forms.ModelForm):
    class Meta:
        model = StandbyRotationEntry
        fields = [
            "order",
            "name",
            "technology",
            "primary_number",
            "backup_name",
            "backup_number",
            "is_available",
        ]
        widgets = {
            "order": forms.NumberInput(attrs={"class": "form-control form-control-sm", "min": 1}),
            "name": forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "Name"}),
            "technology": forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "Technology"}),
            "primary_number": forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "Primary #"}),
            "backup_name": forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "Backup name"}),
            "backup_number": forms.TextInput(attrs={"class": "form-control form-control-sm", "placeholder": "Backup #"}),
            "is_available": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


StandbyRotationEntryFormSet = inlineformset_factory(
    StandbyRotationWeek,
    StandbyRotationEntry,
    form=StandbyRotationEntryForm,
    fields=["order", "name", "technology", "primary_number", "backup_name", "backup_number", "is_available"],
    extra=0,
    can_delete=True,
    min_num=1,
    validate_min=False,
)

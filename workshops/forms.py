from django import forms
from django.utils import timezone

from workshop_portal.mixins import BootstrapFormMixin

from .models import MAX_SEATS, Category, Workshop


class WorkshopForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Workshop
        fields = [
            "title", "speaker_name", "speaker_title", "category", "date", "start_time", "end_time",
            "venue", "seat_limit", "description", "registration_open",
        ]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "start_time": forms.TimeInput(attrs={"type": "time"}, format="%H:%M"),
            "end_time": forms.TimeInput(attrs={"type": "time", "data-after": "id_start_time"}),
            "seat_limit": forms.NumberInput(attrs={"min": 1, "max": MAX_SEATS, "step": 1}),
            "description": forms.Textarea(attrs={"rows": 6, "minlength": 20}),
        }
        labels = {"registration_open": "Registration is open"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.all()
        self.fields["category"].required = True
        self.fields["category"].empty_label = "Choose a category"
        self.fields["title"].widget.attrs["minlength"] = 5
        self.fields["date"].widget.attrs["min"] = timezone.localdate().isoformat()

    def clean_title(self):
        title = " ".join(self.cleaned_data["title"].split())
        if len(title) < 5:
            raise forms.ValidationError("The title must be at least 5 characters long.")
        return title

    def clean_speaker_name(self):
        name = " ".join(self.cleaned_data["speaker_name"].split())
        if len(name) < 3:
            raise forms.ValidationError("Please enter the speaker's full name.")
        return name

    def clean_description(self):
        text = self.cleaned_data["description"].strip()
        if len(text) < 20:
            raise forms.ValidationError("Please describe the workshop in at least 20 characters.")
        return text

    def clean_date(self):
        date = self.cleaned_data["date"]
        creating = self.instance.pk is None
        if (creating or "date" in self.changed_data) and date < timezone.localdate():
            raise forms.ValidationError("The session date cannot be in the past.")
        if date.year > timezone.localdate().year + 3:
            raise forms.ValidationError("The session date is too far in the future.")
        return date

    def clean_seat_limit(self):
        seats = self.cleaned_data["seat_limit"]
        if seats < 1:
            raise forms.ValidationError("Seat capacity must be a positive whole number.")
        if self.instance.pk:
            taken = self.instance.registrations.count()
            if seats < taken:
                raise forms.ValidationError(
                    f"{taken} students have already registered, so the seat limit cannot be below {taken}."
                )
        return seats

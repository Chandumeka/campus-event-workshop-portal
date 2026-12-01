from datetime import timedelta

from django import forms
from django.utils import timezone

from workshop_portal.mixins import BootstrapFormMixin

from .models import Proposal


class ProposalForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Proposal
        fields = [
            "title", "speaker_name", "suggested_date", "venue", "expected_capacity",
            "description", "submitter_name", "submitter_email",
        ]
        widgets = {
            "suggested_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "expected_capacity": forms.NumberInput(attrs={"min": 1, "max": 500, "step": 1}),
            "description": forms.Textarea(attrs={"rows": 6, "minlength": 30}),
        }
        labels = {"submitter_name": "Your name", "submitter_email": "Your email"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        tomorrow = timezone.localdate() + timedelta(days=1)
        self.fields["suggested_date"].widget.attrs["min"] = tomorrow.isoformat()
        self.fields["title"].widget.attrs["minlength"] = 5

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

    def clean_suggested_date(self):
        date = self.cleaned_data["suggested_date"]
        today = timezone.localdate()
        if date <= today:
            raise forms.ValidationError("The suggested date must be in the future.")
        if date > today + timedelta(days=730):
            raise forms.ValidationError("The suggested date must be within the next two years.")
        return date

    def clean_expected_capacity(self):
        capacity = self.cleaned_data["expected_capacity"]
        if capacity < 1:
            raise forms.ValidationError("Seat capacity must be a positive whole number.")
        return capacity

    def clean_description(self):
        text = self.cleaned_data["description"].strip()
        if len(text) < 30:
            raise forms.ValidationError("Please describe the workshop in at least 30 characters.")
        return text

    def clean_submitter_email(self):
        return self.cleaned_data["submitter_email"].strip().lower()

    def clean(self):
        cleaned = super().clean()
        title, date = cleaned.get("title"), cleaned.get("suggested_date")
        if title and date and Proposal.objects.filter(
            title__iexact=title, suggested_date=date, status=Proposal.Status.PENDING
        ).exists():
            self.add_error("title", "A pending proposal with this title and date already exists.")
        return cleaned


class ProposalReviewForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Proposal
        fields = ["status", "reviewer_notes"]
        widgets = {"reviewer_notes": forms.Textarea(attrs={"rows": 4})}
        labels = {"reviewer_notes": "Notes for the submitter"}

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("status") == Proposal.Status.REJECTED and not (cleaned.get("reviewer_notes") or "").strip():
            self.add_error("reviewer_notes", "Please explain why the proposal is being rejected.")
        return cleaned

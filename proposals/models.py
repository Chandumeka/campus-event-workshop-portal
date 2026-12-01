from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Proposal(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending review"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    title = models.CharField("Proposed workshop title", max_length=200)
    speaker_name = models.CharField("Proposed speaker name", max_length=120)
    suggested_date = models.DateField()
    venue = models.CharField("Proposed venue", max_length=150)
    expected_capacity = models.PositiveIntegerField(
        "Expected seat capacity", validators=[MinValueValidator(1), MaxValueValidator(500)]
    )
    description = models.TextField("Workshop description")
    submitter_name = models.CharField(max_length=150)
    submitter_email = models.EmailField()
    submitter = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="proposals"
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    reviewer_notes = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="proposals_reviewed"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"

    @property
    def status_class(self):
        return {"pending": "warning", "approved": "success", "rejected": "danger"}[self.status]

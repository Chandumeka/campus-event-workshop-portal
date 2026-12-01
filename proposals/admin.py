from django.contrib import admin

from .models import Proposal


@admin.register(Proposal)
class ProposalAdmin(admin.ModelAdmin):
    list_display = ("title", "speaker_name", "suggested_date", "status", "submitter_name", "created_at")
    list_filter = ("status",)
    search_fields = ("title", "speaker_name", "submitter_name", "submitter_email")

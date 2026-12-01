from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.permissions import CoordinatorRequiredMixin, is_coordinator
from workshops.views import build_page_context

from .forms import ProposalForm, ProposalReviewForm
from .models import Proposal

from django.views import View


@login_required
def submit(request):
    user = request.user
    if request.method == "POST":
        form = ProposalForm(request.POST)
        if form.is_valid():
            proposal = form.save(commit=False)
            proposal.submitter = user
            proposal.save()
            messages.success(request, "Thank you! Your proposal has been submitted for review.")
            return redirect("proposals:mine")
    else:
        form = ProposalForm(initial={"submitter_name": user.get_full_name() or user.username, "submitter_email": user.email})
    return render(request, "proposals/proposal_form.html", {"form": form})


@login_required
def mine(request):
    proposals = Proposal.objects.filter(submitter=request.user)
    return render(request, "proposals/proposal_mine.html", {"proposals": proposals})


class ProposalManageView(CoordinatorRequiredMixin, View):
    per_page = 10

    def get(self, request):
        proposals = Proposal.objects.select_related("submitter")
        status = request.GET.get("status", "")
        if status in Proposal.Status.values:
            proposals = proposals.filter(status=status)
        else:
            status = ""
        query = request.GET.get("q", "").strip()
        if query:
            proposals = proposals.filter(
                Q(title__icontains=query) | Q(speaker_name__icontains=query) | Q(submitter_name__icontains=query)
            )
        context = build_page_context(request, proposals, self.per_page)
        context.update(
            status=status, query=query, statuses=Proposal.Status.choices,
            counts={value: Proposal.objects.filter(status=value).count() for value in Proposal.Status.values},
        )
        return render(request, "proposals/proposal_manage.html", context)


class ProposalReviewView(CoordinatorRequiredMixin, View):
    def get(self, request, pk):
        proposal = get_object_or_404(Proposal, pk=pk)
        return render(request, "proposals/proposal_review.html", {"proposal": proposal, "form": ProposalReviewForm(instance=proposal)})

    def post(self, request, pk):
        proposal = get_object_or_404(Proposal, pk=pk)
        form = ProposalReviewForm(request.POST, instance=proposal)
        if form.is_valid():
            reviewed = form.save(commit=False)
            reviewed.reviewed_by = request.user
            reviewed.reviewed_at = timezone.now()
            reviewed.save()
            messages.success(request, f"Proposal marked as {reviewed.get_status_display().lower()}.")
            return redirect("proposals:manage")
        return render(request, "proposals/proposal_review.html", {"proposal": proposal, "form": form})

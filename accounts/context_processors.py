from .permissions import is_coordinator


def portal(request):
    """Makes role information (and the pending-proposal badge) available to every template."""
    coordinator = is_coordinator(request.user)
    context = {"is_coordinator": coordinator}
    if coordinator:
        from proposals.models import Proposal

        context["pending_proposals_count"] = Proposal.objects.filter(status=Proposal.Status.PENDING).count()
    return context

from django.contrib.auth.mixins import LoginRequiredMixin

COORDINATOR_GROUP = "Coordinators"


def is_coordinator(user):
    """Coordinators are superusers, staff, or members of the 'Coordinators' group."""
    if not user.is_authenticated:
        return False
    if user.is_superuser or user.is_staff:
        return True
    return user.groups.filter(name=COORDINATOR_GROUP).exists()


class CoordinatorRequiredMixin(LoginRequiredMixin):
    """Anonymous -> redirect to login. Logged in but not a coordinator -> 403."""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and not is_coordinator(request.user):
            return self.handle_no_permission()
        return super().dispatch(request, *args, **kwargs)

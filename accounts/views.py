from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render

from proposals.models import Proposal
from workshops.models import Registration

from .forms import LoginForm, ProfileEditForm, SignupForm


class PortalLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(self.request, f"Welcome back, {form.get_user().first_name or form.get_user().username}!")
        return super().form_valid(form)


def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    if request.method == "POST":
        form = SignupForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            login(request, user, backend="accounts.backends.EmailOrUsernameBackend")
            messages.success(request, "Your account has been created. Welcome to the portal!")
            return redirect("dashboard")
    else:
        form = SignupForm()
    return render(request, "accounts/signup.html", {"form": form})


@login_required
def profile(request):
    context = {
        "profile": request.user.profile,
        "registration_count": Registration.objects.filter(user=request.user).count(),
        "proposal_count": Proposal.objects.filter(submitter=request.user).count(),
        "workshop_count": request.user.workshops_created.count(),
        "registrations": Registration.objects.filter(user=request.user)
        .select_related("workshop", "workshop__category")
        .order_by("-workshop__date")[:5],
    }
    return render(request, "accounts/profile.html", context)


@login_required
def profile_edit(request):
    profile_obj = request.user.profile
    if request.method == "POST":
        form = ProfileEditForm(request.POST, request.FILES, instance=profile_obj, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("accounts:profile")
    else:
        form = ProfileEditForm(instance=profile_obj, user=request.user)
    return render(request, "accounts/profile_edit.html", {"form": form, "profile": profile_obj})

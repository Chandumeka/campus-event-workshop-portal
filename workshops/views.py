from itertools import chain

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, UpdateView

from accounts.permissions import is_coordinator
from proposals.models import Proposal

from .forms import WorkshopForm
from .models import Category, Registration, Workshop

User = get_user_model()

WORKSHOPS_PER_PAGE = 5  # required by the brief: exactly 5 per page
MANAGE_PER_PAGE = 8


def build_page_context(request, queryset, per_page):
    """Safe pagination: invalid page -> page 1, out-of-range page -> last page."""
    paginator = Paginator(queryset, per_page)
    try:
        requested = int(request.GET.get("page", 1))
    except (TypeError, ValueError):
        requested = 1  # not a number -> first page
    if requested < 1:
        requested = 1  # zero / negative -> first page
    # get_page() clamps numbers beyond the end to the last page and handles empty lists.
    page_obj = paginator.get_page(requested)
    params = request.GET.copy()
    params.pop("page", None)
    return {
        "page_obj": page_obj,
        "paginator": paginator,
        "page_range": paginator.get_elided_page_range(page_obj.number, on_each_side=1, on_ends=1),
        "querystring": params.urlencode(),
    }


# ------------------------------------------------------------------ public pages
def home(request):
    today = timezone.localdate()
    upcoming = Workshop.objects.upcoming().select_related("category").with_counts()
    context = {
        "next_session": upcoming.first(),
        "featured": upcoming.order_by("-registered_count", "date", "start_time")[:3],
        "timeline": upcoming[:5],
        "categories": Category.objects.annotate(
            upcoming_count=Count("workshops", filter=Q(workshops__date__gte=today), distinct=True)
        ),
        "speakers": Workshop.objects.exclude(speaker_name="")
        .values("speaker_name", "speaker_title")
        .annotate(sessions=Count("id"))
        .order_by("-sessions", "speaker_name")[:6],
        "stats": {
            "workshops": Workshop.objects.count(),
            "speakers": Workshop.objects.values("speaker_name").distinct().count(),
            "students": User.objects.filter(is_active=True).count(),
            "registrations": Registration.objects.count(),
        },
    }
    return render(request, "home.html", context)


def about(request):
    return render(request, "about.html", {"category_list": Category.objects.all()})


def workshop_list(request):
    when = request.GET.get("when", "upcoming")
    if when not in {"upcoming", "past", "all"}:
        when = "upcoming"
    query = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "").strip()

    workshops = Workshop.objects.select_related("category").with_counts()
    if when == "upcoming":
        workshops = workshops.upcoming().order_by("date", "start_time")
    elif when == "past":
        workshops = workshops.past().order_by("-date", "-start_time")
    else:
        workshops = workshops.order_by("-date", "-start_time")
    if category_slug:
        workshops = workshops.filter(category__slug=category_slug)
    if query:
        workshops = workshops.filter(
            Q(title__icontains=query) | Q(speaker_name__icontains=query)
            | Q(venue__icontains=query) | Q(description__icontains=query)
        )

    context = build_page_context(request, workshops, WORKSHOPS_PER_PAGE)
    attach_registration_flags(request.user, context["page_obj"])
    context.update(
        {
            "when": when,
            "query": query,
            "category_slug": category_slug,
            "categories": Category.objects.all(),
            "total_count": context["paginator"].count,
        }
    )
    return render(request, "workshops/workshop_list.html", context)


def attach_registration_flags(user, workshops):
    """Marks each workshop on the page with ``user_registered`` for the card badge."""
    registered = set()
    if user.is_authenticated:
        registered = set(
            Registration.objects.filter(user=user, workshop__in=list(workshops)).values_list("workshop_id", flat=True)
        )
    for workshop in workshops:
        workshop.user_registered = workshop.pk in registered


class WorkshopDetailView(DetailView):
    template_name = "workshops/workshop_detail.html"
    context_object_name = "workshop"

    def get_queryset(self):
        return Workshop.objects.select_related("category", "created_by").with_counts()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        workshop = self.object
        user = self.request.user
        can_manage = can_manage_workshop(user, workshop)
        context.update(
            {
                "user_registered": user.is_authenticated and workshop.registrations.filter(user=user).exists(),
                "can_manage": can_manage,
                "registrations": workshop.registrations.select_related("user", "user__profile") if can_manage else None,
                "related": Workshop.objects.upcoming().filter(category=workshop.category)
                .exclude(pk=workshop.pk).select_related("category").with_counts()[:3],
            }
        )
        return context


# ------------------------------------------------------------------ permissions
def can_manage_workshop(user, workshop):
    return user.is_authenticated and (is_coordinator(user) or workshop.created_by_id == user.id)


class OwnerOrCoordinatorMixin(LoginRequiredMixin):
    """Only the workshop's creator or a coordinator may edit/delete it."""

    def get_object(self, queryset=None):
        workshop = super().get_object(queryset)
        if not can_manage_workshop(self.request.user, workshop):
            raise PermissionDenied
        return workshop


# ------------------------------------------------------------------ CRUD
class WorkshopCreateView(LoginRequiredMixin, CreateView):
    model = Workshop
    form_class = WorkshopForm
    template_name = "workshops/workshop_form.html"

    def get_initial(self):
        initial = super().get_initial()
        proposal_id = self.request.GET.get("proposal", "")
        if proposal_id.isdigit() and is_coordinator(self.request.user):
            proposal = Proposal.objects.filter(pk=proposal_id).first()
            if proposal:
                initial.update(
                    title=proposal.title, speaker_name=proposal.speaker_name, date=proposal.suggested_date,
                    venue=proposal.venue, seat_limit=proposal.expected_capacity, description=proposal.description,
                )
        return initial

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, f"“{form.instance.title}” has been created.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(page_title="Create a workshop", submit_label="Create workshop")
        return context


class WorkshopUpdateView(OwnerOrCoordinatorMixin, UpdateView):
    model = Workshop
    form_class = WorkshopForm
    template_name = "workshops/workshop_form.html"

    def form_valid(self, form):
        messages.success(self.request, f"“{form.instance.title}” has been updated.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(page_title="Edit workshop", submit_label="Save changes")
        return context


class WorkshopDeleteView(OwnerOrCoordinatorMixin, DeleteView):
    model = Workshop
    template_name = "workshops/workshop_confirm_delete.html"
    success_url = reverse_lazy("workshops:manage")

    def get_queryset(self):
        return Workshop.objects.with_counts()

    def form_valid(self, form):
        messages.success(self.request, f"“{self.object.title}” has been deleted.")
        return super().form_valid(form)


@login_required
def workshop_manage(request):
    """Management table: coordinators see every workshop, other users only their own."""
    workshops = Workshop.objects.select_related("category", "created_by").with_counts()
    if not is_coordinator(request.user):
        workshops = workshops.filter(created_by=request.user)
    query = request.GET.get("q", "").strip()
    if query:
        workshops = workshops.filter(Q(title__icontains=query) | Q(speaker_name__icontains=query) | Q(venue__icontains=query))
    context = build_page_context(request, workshops.order_by("-date", "-start_time"), MANAGE_PER_PAGE)
    context.update(query=query, total_count=context["paginator"].count)
    return render(request, "workshops/workshop_manage.html", context)


# ------------------------------------------------------------------ registration
@login_required
@require_POST
def register(request, pk):
    with transaction.atomic():
        workshop = get_object_or_404(Workshop.objects.select_for_update(), pk=pk)
        if workshop.is_past:
            messages.error(request, "This workshop has already taken place.")
        elif not workshop.registration_open:
            messages.error(request, "Registration for this workshop is closed.")
        elif workshop.registrations.filter(user=request.user).exists():
            messages.info(request, "You are already registered for this workshop.")
        elif workshop.registrations.count() >= workshop.seat_limit:
            messages.error(request, "Sorry, this workshop is full.")
        else:
            Registration.objects.create(workshop=workshop, user=request.user)
            messages.success(request, f"You're in! Your seat for “{workshop.title}” is confirmed.")
    return redirect(workshop)


@login_required
@require_POST
def cancel_registration(request, pk):
    workshop = get_object_or_404(Workshop, pk=pk)
    deleted, _ = Registration.objects.filter(workshop=workshop, user=request.user).delete()
    if deleted:
        messages.success(request, "Your registration has been cancelled.")
    else:
        messages.info(request, "You were not registered for this workshop.")
    return redirect(workshop)


# ------------------------------------------------------------------ dashboard
@login_required
def dashboard(request):
    user = request.user
    coordinator = is_coordinator(user)
    now = timezone.now()

    if coordinator:
        workshops = Workshop.objects.all()
        registrations = Registration.objects.all()
        proposals = Proposal.objects.all()
        stats = [
            ("Total workshops", workshops.count(), "bi-calendar2-event", "blue"),
            ("Upcoming", workshops.upcoming().count(), "bi-rocket-takeoff", "violet"),
            ("Seat registrations", registrations.count(), "bi-people", "cyan"),
            ("Pending proposals", proposals.filter(status=Proposal.Status.PENDING).count(), "bi-inbox", "amber"),
        ]
    else:
        workshops = Workshop.objects.filter(created_by=user)
        registrations = Registration.objects.filter(user=user)
        proposals = Proposal.objects.filter(submitter=user)
        stats = [
            ("My registrations", registrations.count(), "bi-ticket-perforated", "blue"),
            ("Upcoming for me", registrations.filter(workshop__date__gte=timezone.localdate()).count(), "bi-rocket-takeoff", "violet"),
            ("My workshops", workshops.count(), "bi-calendar2-event", "cyan"),
            ("My proposals", proposals.count(), "bi-lightbulb", "amber"),
        ]

    activity = []
    for w in workshops.select_related("created_by").order_by("-created_at")[:6]:
        who = w.created_by.get_full_name() or w.created_by.username if w.created_by else "The department"
        activity.append({"icon": "bi-calendar-plus", "text": f"{who} scheduled “{w.title}”", "when": w.created_at, "url": w.get_absolute_url()})
    for r in registrations.select_related("user", "workshop").order_by("-created_at")[:6]:
        who = "You" if r.user_id == user.id else (r.user.get_full_name() or r.user.username)
        activity.append({"icon": "bi-person-check", "text": f"{who} registered for “{r.workshop.title}”", "when": r.created_at, "url": r.workshop.get_absolute_url()})
    for p in proposals.order_by("-created_at")[:6]:
        activity.append({"icon": "bi-lightbulb", "text": f"Proposal “{p.title}” — {p.get_status_display().lower()}", "when": p.created_at,
                         "url": reverse_lazy("proposals:review", args=[p.pk]) if coordinator else reverse_lazy("proposals:mine")})
    activity.sort(key=lambda item: item["when"], reverse=True)

    upcoming_registered = list(
        Workshop.objects.filter(registrations__user=user, date__gte=timezone.localdate())
        .select_related("category").with_counts().order_by("date", "start_time")[:4]
    )
    for workshop in upcoming_registered:
        workshop.user_registered = True
    context = {
        "stats": stats,
        "activity": activity[:8],
        "upcoming_registered": upcoming_registered,
        "recent_workshops": workshops.select_related("category").with_counts().order_by("-created_at")[:5],
        "profile": user.profile,
        "now": now,
    }
    return render(request, "dashboard/dashboard.html", context)

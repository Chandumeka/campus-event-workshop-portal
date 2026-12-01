from datetime import date, time, timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import WorkshopForm
from .models import Category, Registration, Workshop

User = get_user_model()


def future(days=7):
    return timezone.localdate() + timedelta(days=days)


def make_workshop(**overrides):
    category = Category.objects.first()
    data = dict(
        title="Intro to Testing", speaker_name="Dr. Test", category=category, date=future(),
        start_time=time(10, 0), end_time=time(12, 0), venue="Lab 1", seat_limit=10,
        description="A long enough description for the workshop.",
    )
    data.update(overrides)
    return Workshop.objects.create(**data)


def form_data(**overrides):
    data = {
        "title": "Practical Django", "speaker_name": "Prof. Rao", "speaker_title": "", "category": Category.objects.first().pk,
        "date": future().isoformat(), "start_time": "10:00", "end_time": "12:00", "venue": "Lab 2",
        "seat_limit": "25", "description": "Build and deploy a Django application end to end.", "registration_open": "on",
    }
    data.update(overrides)
    return data


class BaseCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user("student", "student@example.com", "pw-Str0ng!1")
        cls.other = User.objects.create_user("other", "other@example.com", "pw-Str0ng!1")
        cls.coordinator = User.objects.create_user("coord", "coord@example.com", "pw-Str0ng!1")
        cls.coordinator.groups.add(Group.objects.get(name="Coordinators"))


class WorkshopModelTests(BaseCase):
    def test_default_categories_exist_from_migration(self):
        self.assertGreaterEqual(Category.objects.count(), 6)

    def test_end_must_be_after_start(self):
        workshop = Workshop(title="X title", speaker_name="Y", date=future(), start_time=time(12), end_time=time(10), venue="V", seat_limit=5, description="d")
        with self.assertRaises(ValidationError) as ctx:
            workshop.full_clean()
        self.assertIn("end_time", ctx.exception.message_dict)

    def test_duration_limits(self):
        short = Workshop(title="Short one", speaker_name="Y", date=future(), start_time=time(10), end_time=time(10, 5), venue="V", seat_limit=5, description="d")
        with self.assertRaises(ValidationError):
            short.full_clean()
        long = Workshop(title="Long one", speaker_name="Y", date=future(), start_time=time(6), end_time=time(18), venue="V", seat_limit=5, description="d")
        with self.assertRaises(ValidationError):
            long.full_clean()

    def test_database_constraints(self):
        with self.assertRaises(IntegrityError):
            make_workshop(seat_limit=0)

    def test_seat_and_status_properties(self):
        workshop = make_workshop(seat_limit=2)
        self.assertEqual(workshop.seats_left, 2)
        self.assertEqual(workshop.status_label, "Filling fast")
        Registration.objects.create(workshop=workshop, user=self.student)
        Registration.objects.create(workshop=workshop, user=self.other)
        self.assertEqual(workshop.seats_left, 0)
        self.assertEqual(workshop.status_label, "Full")
        self.assertFalse(workshop.can_register)

    def test_past_status(self):
        past = make_workshop(title="Old session", date=timezone.localdate() - timedelta(days=3))
        self.assertTrue(past.is_past)
        self.assertEqual(past.status_label, "Completed")

    def test_unique_registration(self):
        workshop = make_workshop()
        Registration.objects.create(workshop=workshop, user=self.student)
        with self.assertRaises(IntegrityError):
            Registration.objects.create(workshop=workshop, user=self.student)


class WorkshopFormTests(BaseCase):
    def test_valid_form(self):
        self.assertTrue(WorkshopForm(form_data()).is_valid())

    def test_required_fields(self):
        form = WorkshopForm({})
        self.assertFalse(form.is_valid())
        for field in ("title", "speaker_name", "date", "start_time", "end_time", "venue", "seat_limit", "description", "category"):
            self.assertIn(field, form.errors)

    def test_end_before_start(self):
        form = WorkshopForm(form_data(start_time="14:00", end_time="13:00"))
        self.assertIn("end_time", form.errors)

    def test_seat_limit_must_be_positive_integer(self):
        for bad in ("0", "-5", "abc", "2.5", ""):
            self.assertIn("seat_limit", WorkshopForm(form_data(seat_limit=bad)).errors, bad)

    def test_invalid_and_past_dates(self):
        self.assertIn("date", WorkshopForm(form_data(date="2026-13-45")).errors)
        self.assertIn("date", WorkshopForm(form_data(date=(timezone.localdate() - timedelta(days=1)).isoformat())).errors)

    def test_duplicate_workshop_rejected(self):
        existing = make_workshop(title="Practical Django", date=future(), start_time=time(10, 0))
        form = WorkshopForm(form_data(title="practical django"))
        self.assertIn("title", form.errors)

    def test_cannot_lower_seat_limit_below_registrations(self):
        workshop = make_workshop(seat_limit=5)
        for user in (self.student, self.other):
            Registration.objects.create(workshop=workshop, user=user)
        form = WorkshopForm(form_data(title=workshop.title, date=workshop.date.isoformat(), seat_limit="1"), instance=workshop)
        self.assertIn("seat_limit", form.errors)


class WorkshopCrudTests(BaseCase):
    def test_create_requires_login(self):
        response = self.client.get(reverse("workshops:create"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)
        self.client.post(reverse("workshops:create"), form_data())
        self.assertEqual(Workshop.objects.count(), 0)

    def test_create_saves_to_database_with_owner(self):
        self.client.force_login(self.student)
        response = self.client.post(reverse("workshops:create"), form_data())
        workshop = Workshop.objects.get(title="Practical Django")
        self.assertRedirects(response, workshop.get_absolute_url())
        self.assertEqual(workshop.created_by, self.student)
        self.assertEqual(workshop.seat_limit, 25)

    def test_invalid_create_saves_nothing_and_shows_errors(self):
        self.client.force_login(self.student)
        response = self.client.post(reverse("workshops:create"), form_data(seat_limit="0", end_time="09:00"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "End time must be later than start time")
        self.assertEqual(Workshop.objects.count(), 0)

    def test_detail_shows_dynamic_content(self):
        workshop = make_workshop(title="Dynamic Detail", speaker_name="Dr. Vega", venue="Hall Z")
        response = self.client.get(workshop.get_absolute_url())
        for text in ("Dynamic Detail", "Dr. Vega", "Hall Z", "of 10 seats left"):
            self.assertContains(response, text)

    def test_detail_404_for_missing(self):
        self.assertEqual(self.client.get(reverse("workshops:detail", args=[9999])).status_code, 404)

    def test_owner_can_update_with_prefilled_form(self):
        workshop = make_workshop(created_by=self.student)
        self.client.force_login(self.student)
        response = self.client.get(reverse("workshops:edit", args=[workshop.pk]))
        self.assertContains(response, 'value="Intro to Testing"')
        response = self.client.post(reverse("workshops:edit", args=[workshop.pk]), form_data(title="Renamed Workshop", date=workshop.date.isoformat()))
        workshop.refresh_from_db()
        self.assertEqual(workshop.title, "Renamed Workshop")

    def test_non_owner_cannot_update_or_delete(self):
        workshop = make_workshop(created_by=self.student)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("workshops:edit", args=[workshop.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("workshops:edit", args=[workshop.pk]), form_data(title="Hacked title")).status_code, 403)
        self.assertEqual(self.client.get(reverse("workshops:delete", args=[workshop.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("workshops:delete", args=[workshop.pk])).status_code, 403)
        self.assertTrue(Workshop.objects.filter(pk=workshop.pk).exists())
        workshop.refresh_from_db()
        self.assertEqual(workshop.title, "Intro to Testing")

    def test_anonymous_cannot_delete(self):
        workshop = make_workshop()
        response = self.client.post(reverse("workshops:delete", args=[workshop.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Workshop.objects.filter(pk=workshop.pk).exists())

    def test_coordinator_can_edit_and_delete_any(self):
        workshop = make_workshop(created_by=self.student)
        self.client.force_login(self.coordinator)
        self.assertEqual(self.client.get(reverse("workshops:edit", args=[workshop.pk])).status_code, 200)
        page = self.client.get(reverse("workshops:delete", args=[workshop.pk]))
        self.assertContains(page, "Delete “Intro to Testing”?")
        self.client.post(reverse("workshops:delete", args=[workshop.pk]))
        self.assertFalse(Workshop.objects.filter(pk=workshop.pk).exists())

    def test_delete_get_does_not_delete(self):
        workshop = make_workshop(created_by=self.student)
        self.client.force_login(self.student)
        self.client.get(reverse("workshops:delete", args=[workshop.pk]))
        self.assertTrue(Workshop.objects.filter(pk=workshop.pk).exists())

    def test_manage_page_scopes_by_role(self):
        make_workshop(title="Mine", created_by=self.student)
        make_workshop(title="Theirs", created_by=self.other)
        self.client.force_login(self.student)
        response = self.client.get(reverse("workshops:manage"))
        self.assertContains(response, "Mine")
        self.assertNotContains(response, "Theirs")
        self.client.force_login(self.coordinator)
        response = self.client.get(reverse("workshops:manage"))
        self.assertContains(response, "Mine")
        self.assertContains(response, "Theirs")


class PaginationTests(BaseCase):
    def make_many(self, count):
        for i in range(count):
            make_workshop(title=f"Workshop number {i:02d}", date=future(1 + i))

    def test_exactly_five_per_page(self):
        self.make_many(12)
        response = self.client.get(reverse("workshops:list"))
        self.assertEqual(len(response.context["page_obj"].object_list), 5)
        self.assertEqual(response.context["paginator"].num_pages, 3)
        self.assertContains(response, "Next")
        self.assertContains(response, "Page 1 of 3")
        response = self.client.get(reverse("workshops:list") + "?page=3")
        self.assertEqual(len(response.context["page_obj"].object_list), 2)

    def test_invalid_page_falls_back_to_first(self):
        self.make_many(7)
        for bad in ("abc", "0", "-1", "", "1.5"):
            response = self.client.get(reverse("workshops:list"), {"page": bad})
            self.assertEqual(response.status_code, 200, bad)
            self.assertEqual(response.context["page_obj"].number, 1, bad)

    def test_out_of_range_page_shows_last_page(self):
        self.make_many(7)
        response = self.client.get(reverse("workshops:list") + "?page=999")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 2)

    def test_empty_list_is_handled(self):
        response = self.client.get(reverse("workshops:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No workshops match")
        self.assertEqual(len(response.context["page_obj"].object_list), 0)

    def test_upcoming_and_past_filters(self):
        make_workshop(title="Future session")
        make_workshop(title="Archived talk", date=timezone.localdate() - timedelta(days=5))
        upcoming = self.client.get(reverse("workshops:list"))
        self.assertContains(upcoming, "Future session")
        self.assertNotContains(upcoming, "Archived talk")
        past = self.client.get(reverse("workshops:list") + "?when=past")
        self.assertContains(past, "Archived talk")
        self.assertNotContains(past, "Future session")

    def test_pagination_links_keep_filters(self):
        self.make_many(8)
        response = self.client.get(reverse("workshops:list") + "?q=Workshop&page=1")
        self.assertContains(response, "q=Workshop&amp;page=2")


class RegistrationTests(BaseCase):
    def test_register_and_cancel(self):
        workshop = make_workshop()
        self.client.force_login(self.student)
        self.client.post(reverse("workshops:register", args=[workshop.pk]))
        self.assertTrue(Registration.objects.filter(workshop=workshop, user=self.student).exists())
        self.client.post(reverse("workshops:register", args=[workshop.pk]))
        self.assertEqual(Registration.objects.filter(workshop=workshop).count(), 1)
        self.client.post(reverse("workshops:cancel", args=[workshop.pk]))
        self.assertFalse(Registration.objects.filter(workshop=workshop).exists())

    def test_cannot_exceed_seat_limit(self):
        workshop = make_workshop(seat_limit=1)
        Registration.objects.create(workshop=workshop, user=self.other)
        self.client.force_login(self.student)
        self.client.post(reverse("workshops:register", args=[workshop.pk]))
        self.assertEqual(workshop.registrations.count(), 1)
        self.assertFalse(workshop.registrations.filter(user=self.student).exists())

    def test_cannot_register_when_closed_or_past(self):
        closed = make_workshop(title="Closed one", registration_open=False)
        past = make_workshop(title="Past one", date=timezone.localdate() - timedelta(days=2))
        self.client.force_login(self.student)
        for workshop in (closed, past):
            self.client.post(reverse("workshops:register", args=[workshop.pk]))
            self.assertEqual(workshop.registrations.count(), 0)

    def test_register_requires_login_and_post(self):
        workshop = make_workshop()
        self.client.post(reverse("workshops:register", args=[workshop.pk]))
        self.assertEqual(workshop.registrations.count(), 0)
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("workshops:register", args=[workshop.pk])).status_code, 405)


class PageTests(BaseCase):
    def test_public_pages_render(self):
        make_workshop()
        for name in ("home", "about", "workshops:list", "accounts:login", "accounts:signup"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_home_shows_database_workshops_and_stats(self):
        make_workshop(title="Shown on the homepage")
        response = self.client.get(reverse("home"))
        self.assertContains(response, "Shown on the homepage")
        self.assertContains(response, "Discover.")
        self.assertEqual(response.context["stats"]["workshops"], 1)

    def test_home_with_empty_database(self):
        self.assertEqual(self.client.get(reverse("home")).status_code, 200)

    def test_dashboard_requires_login(self):
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_dashboard_renders_for_student_and_coordinator(self):
        make_workshop(created_by=self.coordinator)
        for user in (self.student, self.coordinator):
            self.client.force_login(user)
            self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)

    def test_custom_404_page(self):
        response = self.client.get("/definitely/not/here/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "couldn't find that page", status_code=404)

    def test_csrf_token_in_forms(self):
        self.client.force_login(self.student)
        for url in (reverse("workshops:create"), reverse("proposals:submit"), reverse("accounts:profile_edit")):
            self.assertContains(self.client.get(url), "csrfmiddlewaretoken")


class SeedCommandTests(TestCase):
    def test_seed_command_is_idempotent(self):
        from django.core.management import call_command
        call_command("seed_workshops", verbosity=0)
        count = Workshop.objects.count()
        call_command("seed_workshops", verbosity=0)
        self.assertEqual(Workshop.objects.count(), count)
        self.assertGreater(count, 10)

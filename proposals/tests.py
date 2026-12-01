from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import ProposalForm
from .models import Proposal

User = get_user_model()


def proposal_data(**overrides):
    data = {
        "title": "Intro to Rust", "speaker_name": "Dr. Ferris", "suggested_date": (timezone.localdate() + timedelta(days=20)).isoformat(),
        "venue": "Lab 4", "expected_capacity": "30",
        "description": "A beginner-friendly tour of ownership, borrowing and fearless concurrency.",
        "submitter_name": "Asha Verma", "submitter_email": "asha@example.com",
    }
    data.update(overrides)
    return data


class ProposalBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user("student", "student@example.com", "pw-Str0ng!1")
        cls.coordinator = User.objects.create_user("coord", "coord@example.com", "pw-Str0ng!1")
        cls.coordinator.groups.add(Group.objects.get(name="Coordinators"))


class ProposalFormTests(ProposalBase):
    def test_valid(self):
        self.assertTrue(ProposalForm(proposal_data()).is_valid())

    def test_required_fields(self):
        form = ProposalForm({})
        for field in ("title", "speaker_name", "suggested_date", "venue", "expected_capacity", "description", "submitter_name", "submitter_email"):
            self.assertIn(field, form.errors)

    def test_invalid_email(self):
        self.assertIn("submitter_email", ProposalForm(proposal_data(submitter_email="nope")).errors)

    def test_capacity_must_be_positive_integer(self):
        for bad in ("0", "-3", "x", "1.5", "501"):
            self.assertIn("expected_capacity", ProposalForm(proposal_data(expected_capacity=bad)).errors, bad)

    def test_date_validation(self):
        self.assertIn("suggested_date", ProposalForm(proposal_data(suggested_date="31/02/2030")).errors)
        yesterday = (timezone.localdate() - timedelta(days=1)).isoformat()
        self.assertIn("suggested_date", ProposalForm(proposal_data(suggested_date=yesterday)).errors)
        today = timezone.localdate().isoformat()
        self.assertIn("suggested_date", ProposalForm(proposal_data(suggested_date=today)).errors)

    def test_short_description_rejected(self):
        self.assertIn("description", ProposalForm(proposal_data(description="Too short")).errors)


class ProposalViewTests(ProposalBase):
    def test_submission_requires_login(self):
        response = self.client.post(reverse("proposals:submit"), proposal_data())
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Proposal.objects.count(), 0)

    def test_submit_saves_pending_proposal(self):
        self.client.force_login(self.student)
        response = self.client.post(reverse("proposals:submit"), proposal_data(), follow=True)
        proposal = Proposal.objects.get()
        self.assertEqual(proposal.status, Proposal.Status.PENDING)
        self.assertEqual(proposal.submitter, self.student)
        self.assertContains(response, "Your proposal has been submitted")

    def test_invalid_submission_saves_nothing(self):
        self.client.force_login(self.student)
        response = self.client.post(reverse("proposals:submit"), proposal_data(expected_capacity="0", submitter_email="bad"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Nothing was saved")
        self.assertEqual(Proposal.objects.count(), 0)

    def test_duplicate_pending_proposal_rejected(self):
        self.client.force_login(self.student)
        self.client.post(reverse("proposals:submit"), proposal_data())
        self.client.post(reverse("proposals:submit"), proposal_data())
        self.assertEqual(Proposal.objects.count(), 1)

    def test_my_proposals_only_shows_own(self):
        other = User.objects.create_user("o", "o@example.com", "x")
        Proposal.objects.create(submitter=other, status="pending", suggested_date=timezone.localdate() + timedelta(days=9), expected_capacity=5,
                                title="Not mine", speaker_name="X Y Z", venue="V", description="d" * 40, submitter_name="O", submitter_email="o@example.com")
        self.client.force_login(self.student)
        self.client.post(reverse("proposals:submit"), proposal_data())
        response = self.client.get(reverse("proposals:mine"))
        self.assertContains(response, "Intro to Rust")
        self.assertNotContains(response, "Not mine")


class ProposalReviewTests(ProposalBase):
    def setUp(self):
        self.proposal = Proposal.objects.create(
            title="Review me", speaker_name="Dr. Who", suggested_date=timezone.localdate() + timedelta(days=15), venue="V",
            expected_capacity=20, description="x" * 50, submitter_name="S", submitter_email="s@example.com", submitter=self.student,
        )

    def test_students_cannot_review(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("proposals:manage")).status_code, 403)
        self.assertEqual(self.client.get(reverse("proposals:review", args=[self.proposal.pk])).status_code, 403)
        self.client.post(reverse("proposals:review", args=[self.proposal.pk]), {"status": "approved", "reviewer_notes": ""})
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.status, "pending")

    def test_anonymous_redirected_to_login(self):
        response = self.client.get(reverse("proposals:manage"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_coordinator_lists_and_approves(self):
        self.client.force_login(self.coordinator)
        self.assertContains(self.client.get(reverse("proposals:manage")), "Review me")
        response = self.client.post(reverse("proposals:review", args=[self.proposal.pk]), {"status": "approved", "reviewer_notes": "Great idea"})
        self.assertRedirects(response, reverse("proposals:manage"))
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.status, "approved")
        self.assertEqual(self.proposal.reviewed_by, self.coordinator)
        self.assertIsNotNone(self.proposal.reviewed_at)

    def test_rejection_requires_notes(self):
        self.client.force_login(self.coordinator)
        response = self.client.post(reverse("proposals:review", args=[self.proposal.pk]), {"status": "rejected", "reviewer_notes": ""})
        self.assertContains(response, "explain why")
        self.proposal.refresh_from_db()
        self.assertEqual(self.proposal.status, "pending")

    def test_status_filter(self):
        self.client.force_login(self.coordinator)
        self.assertNotContains(self.client.get(reverse("proposals:manage") + "?status=approved"), "Review me")
        self.assertContains(self.client.get(reverse("proposals:manage") + "?status=pending"), "Review me")

    def test_proposals_stay_separate_from_workshops(self):
        from workshops.models import Workshop
        self.client.force_login(self.coordinator)
        self.client.post(reverse("proposals:review", args=[self.proposal.pk]), {"status": "approved", "reviewer_notes": ""})
        self.assertEqual(Workshop.objects.count(), 0)

    def test_create_workshop_prefilled_from_proposal(self):
        self.client.force_login(self.coordinator)
        response = self.client.get(reverse("workshops:create") + f"?proposal={self.proposal.pk}")
        self.assertContains(response, 'value="Review me"')

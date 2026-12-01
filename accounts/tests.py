import shutil
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from workshop_portal.testing import make_image

from .models import Profile
from .permissions import is_coordinator

User = get_user_model()
TEMP_MEDIA = tempfile.mkdtemp()


def signup_data(**overrides):
    data = {
        "full_name": "Asha Verma", "username": "asha", "email": "asha@example.com",
        "password1": "Str0ng!Pass#2026", "password2": "Str0ng!Pass#2026",
    }
    data.update(overrides)
    return data


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class SignupTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def test_signup_creates_user_profile_and_hashes_password(self):
        response = self.client.post(reverse("accounts:signup"), signup_data(photo=make_image()))
        self.assertRedirects(response, reverse("dashboard"))
        user = User.objects.get(username="asha")
        self.assertEqual(user.get_full_name(), "Asha Verma")
        self.assertNotEqual(user.password, "Str0ng!Pass#2026")
        self.assertTrue(user.password.startswith(("pbkdf2_", "argon2", "bcrypt")))
        self.assertTrue(Profile.objects.get(user=user).photo)

    def test_signup_without_photo_is_allowed(self):
        self.client.post(reverse("accounts:signup"), signup_data())
        self.assertFalse(User.objects.get(username="asha").profile.photo)

    def test_password_mismatch_rejected(self):
        response = self.client.post(reverse("accounts:signup"), signup_data(password2="different"))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="asha").exists())

    def test_weak_password_rejected(self):
        self.client.post(reverse("accounts:signup"), signup_data(password1="12345678", password2="12345678"))
        self.assertFalse(User.objects.filter(username="asha").exists())

    def test_duplicate_email_rejected_case_insensitively(self):
        User.objects.create_user("existing", "ASHA@example.com", "x")
        response = self.client.post(reverse("accounts:signup"), signup_data())
        self.assertContains(response, "already exists")
        self.assertFalse(User.objects.filter(username="asha").exists())

    def test_invalid_email_rejected(self):
        self.client.post(reverse("accounts:signup"), signup_data(email="not-an-email"))
        self.assertFalse(User.objects.filter(username="asha").exists())

    def test_missing_required_fields_rejected(self):
        response = self.client.post(reverse("accounts:signup"), {})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.count(), 0)


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class ImageValidationTests(TestCase):
    def post(self, upload):
        return self.client.post(reverse("accounts:signup"), signup_data(photo=upload))

    def test_accepts_jpg_png_webp(self):
        for index, (name, fmt, ctype) in enumerate(
            [("a.jpg", "JPEG", "image/jpeg"), ("b.jpeg", "JPEG", "image/jpeg"), ("c.png", "PNG", "image/png"), ("d.webp", "WEBP", "image/webp")]
        ):
            data = signup_data(username=f"user{index}", email=f"user{index}@example.com", photo=make_image(name, fmt, content_type=ctype))
            self.client.post(reverse("accounts:signup"), data)
            self.client.logout()
            self.assertTrue(User.objects.get(username=f"user{index}").profile.photo, name)

    def test_rejects_unsupported_extension(self):
        response = self.post(make_image("photo.gif", "GIF", content_type="image/gif"))
        self.assertContains(response, "Unsupported file type")
        self.assertFalse(User.objects.exists())

    def test_rejects_fake_image_content(self):
        fake = SimpleUploadedFile("evil.png", b"<?php echo 'not an image'; ?>", content_type="image/png")
        response = self.post(fake)
        self.assertContains(response, "valid image")
        self.assertFalse(User.objects.exists())

    def test_rejects_image_over_2mb(self):
        big = make_image("big.png", "PNG", size=(1600, 1600))
        padded = SimpleUploadedFile("big.png", big.read() + b"0" * (2 * 1024 * 1024), content_type="image/png")
        response = self.post(padded)
        self.assertContains(response, "2 MB")
        self.assertFalse(User.objects.exists())


class LoginLogoutTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("riya", "riya@example.com", "Str0ng!Pass#2026", first_name="Riya")

    def test_login_with_username(self):
        response = self.client.post(reverse("accounts:login"), {"username": "riya", "password": "Str0ng!Pass#2026"})
        self.assertRedirects(response, reverse("dashboard"))

    def test_login_with_email_any_case(self):
        response = self.client.post(reverse("accounts:login"), {"username": "RIYA@example.com", "password": "Str0ng!Pass#2026"})
        self.assertRedirects(response, reverse("dashboard"))

    def test_wrong_password_shows_error(self):
        response = self.client.post(reverse("accounts:login"), {"username": "riya", "password": "wrong"})
        self.assertContains(response, "Incorrect username/email or password")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_unknown_user_shows_error(self):
        response = self.client.post(reverse("accounts:login"), {"username": "ghost", "password": "whatever"})
        self.assertContains(response, "Incorrect username/email or password")

    def test_logout_requires_post_and_logs_out(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)
        self.client.post(reverse("accounts:logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_redirects_to_next(self):
        response = self.client.post(reverse("accounts:login") + "?next=/workshops/", {"username": "riya", "password": "Str0ng!Pass#2026", "next": "/workshops/"})
        self.assertRedirects(response, "/workshops/")


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class ProfileTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("riya", "riya@example.com", "Str0ng!Pass#2026", first_name="Riya", last_name="Shah")
        cls.other = User.objects.create_user("other", "other@example.com", "Str0ng!Pass#2026")

    def setUp(self):
        self.client.force_login(self.user)

    def edit(self, **overrides):
        data = {"full_name": "Riya Shah", "email": "riya@example.com", "program": "M.Sc. CS", "bio": "Hello"}
        data.update(overrides)
        return self.client.post(reverse("accounts:profile_edit"), data)

    def test_profile_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("accounts:profile"))
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={reverse('accounts:profile')}")

    def test_profile_is_created_automatically(self):
        self.assertTrue(Profile.objects.filter(user=self.user).exists())

    def test_edit_profile_updates_user_and_profile(self):
        response = self.edit(full_name="Riya Q Shah", program="PhD")
        self.assertRedirects(response, reverse("accounts:profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.get_full_name(), "Riya Q Shah")
        self.assertEqual(self.user.profile.program, "PhD")

    def test_upload_then_replace_photo_deletes_old_file(self):
        self.edit(photo=make_image("one.png"))
        first = Path(self.user.profile.__class__.objects.get(user=self.user).photo.path)
        self.assertTrue(first.exists())
        self.edit(photo=make_image("two.png"))
        second = Path(Profile.objects.get(user=self.user).photo.path)
        self.assertTrue(second.exists())
        self.assertNotEqual(first, second)
        self.assertFalse(first.exists(), "old photo should be removed from disk")

    def test_profile_page_displays_uploaded_photo(self):
        self.edit(photo=make_image("one.png"))
        response = self.client.get(reverse("accounts:profile"))
        self.assertContains(response, Profile.objects.get(user=self.user).photo.url)

    def test_invalid_photo_on_edit_is_rejected(self):
        response = self.edit(photo=SimpleUploadedFile("x.png", b"garbage", content_type="image/png"))
        self.assertContains(response, "valid image")
        self.assertFalse(Profile.objects.get(user=self.user).photo)

    def test_cannot_take_another_users_email(self):
        response = self.edit(email="other@example.com")
        self.assertContains(response, "already uses this email")
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "riya@example.com")


class PermissionHelperTests(TestCase):
    def test_roles(self):
        from django.contrib.auth.models import Group
        student = User.objects.create_user("s", "s@example.com", "x")
        coordinator = User.objects.create_user("c", "c@example.com", "x")
        coordinator.groups.add(Group.objects.get(name="Coordinators"))
        staff = User.objects.create_user("st", "st@example.com", "x", is_staff=True)
        self.assertFalse(is_coordinator(student))
        self.assertTrue(is_coordinator(coordinator))
        self.assertTrue(is_coordinator(staff))

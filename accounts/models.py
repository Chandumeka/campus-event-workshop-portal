import uuid
from pathlib import Path

from django.conf import settings
from django.db import models


def profile_photo_path(instance, filename):
    """Store photos under a random name so uploads never collide or leak names."""
    extension = Path(filename).suffix.lower()
    return f"profiles/{uuid.uuid4().hex}{extension}"


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    photo = models.ImageField(upload_to=profile_photo_path, blank=True)
    program = models.CharField("Programme / year", max_length=120, blank=True)
    bio = models.TextField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile of {self.user.username}"

    @property
    def display_name(self):
        return self.user.get_full_name() or self.user.username

    @property
    def initials(self):
        parts = self.display_name.split()
        return "".join(part[0] for part in parts[:2]).upper() or "?"

    def save(self, *args, **kwargs):
        """Delete the previous photo file from disk when it is replaced."""
        old_photo = None
        if self.pk:
            old_photo = Profile.objects.filter(pk=self.pk).values_list("photo", flat=True).first()
        super().save(*args, **kwargs)
        if old_photo and old_photo != self.photo.name:
            self.photo.storage.delete(old_photo)

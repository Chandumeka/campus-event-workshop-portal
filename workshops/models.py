from datetime import datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Count
from django.urls import reverse
from django.utils import timezone

MIN_DURATION_MINUTES = 15
MAX_DURATION_MINUTES = 8 * 60
MAX_SEATS = 1000


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True)
    icon = models.CharField(max_length=40, default="bi-grid", help_text="Bootstrap Icons class, e.g. bi-cpu")
    color = models.CharField(max_length=7, default="#2F6BFF", help_text="Hex colour, e.g. #2F6BFF")

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class WorkshopQuerySet(models.QuerySet):
    def with_counts(self):
        return self.annotate(registered_count=Count("registrations", distinct=True))

    def upcoming(self):
        return self.filter(date__gte=timezone.localdate())

    def past(self):
        return self.filter(date__lt=timezone.localdate())


class Workshop(models.Model):
    title = models.CharField("Workshop title", max_length=200)
    speaker_name = models.CharField(max_length=120)
    speaker_title = models.CharField("Speaker role / affiliation", max_length=150, blank=True)
    category = models.ForeignKey(Category, null=True, on_delete=models.SET_NULL, related_name="workshops")
    date = models.DateField("Session date")
    start_time = models.TimeField()
    end_time = models.TimeField()
    venue = models.CharField(max_length=150)
    seat_limit = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(MAX_SEATS)],
        help_text=f"Between 1 and {MAX_SEATS} seats.",
    )
    description = models.TextField()
    registration_open = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="workshops_created"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = WorkshopQuerySet.as_manager()

    class Meta:
        ordering = ["date", "start_time"]
        constraints = [
            models.CheckConstraint(condition=models.Q(seat_limit__gte=1), name="workshop_seat_limit_positive"),
            models.CheckConstraint(condition=models.Q(end_time__gt=models.F("start_time")), name="workshop_end_after_start"),
        ]

    def __str__(self):
        return f"{self.title} ({self.date})"

    def get_absolute_url(self):
        return reverse("workshops:detail", kwargs={"pk": self.pk})

    # ------------------------------------------------------------ validation
    def clean(self):
        errors = {}
        if self.start_time and self.end_time:
            if self.end_time <= self.start_time:
                errors["end_time"] = "End time must be later than start time."
            else:
                minutes = self.duration_minutes
                if minutes < MIN_DURATION_MINUTES:
                    errors["end_time"] = f"A session must last at least {MIN_DURATION_MINUTES} minutes."
                elif minutes > MAX_DURATION_MINUTES:
                    errors["end_time"] = "A session cannot be longer than 8 hours."
        if self.title and self.date and self.start_time:
            duplicates = Workshop.objects.filter(
                title__iexact=self.title.strip(), date=self.date, start_time=self.start_time
            ).exclude(pk=self.pk)
            if duplicates.exists():
                errors["title"] = "A workshop with this title is already scheduled at the same date and time."
        if errors:
            raise ValidationError(errors)

    # ------------------------------------------------------------ timing
    @property
    def duration_minutes(self):
        return (self.end_time.hour * 60 + self.end_time.minute) - (self.start_time.hour * 60 + self.start_time.minute)

    @property
    def duration_display(self):
        hours, minutes = divmod(self.duration_minutes, 60)
        if hours and minutes:
            return f"{hours}h {minutes}m"
        return f"{hours}h" if hours else f"{minutes}m"

    @property
    def start_datetime(self):
        return timezone.make_aware(datetime.combine(self.date, self.start_time))

    @property
    def end_datetime(self):
        return timezone.make_aware(datetime.combine(self.date, self.end_time))

    @property
    def is_past(self):
        return self.end_datetime < timezone.now()

    # ------------------------------------------------------------ seats & status
    @property
    def seats_taken(self):
        cached = getattr(self, "registered_count", None)
        return cached if cached is not None else self.registrations.count()

    @property
    def seats_left(self):
        return max(self.seat_limit - self.seats_taken, 0)

    @property
    def fill_percent(self):
        return min(100, round(self.seats_taken * 100 / self.seat_limit)) if self.seat_limit else 0

    @property
    def status_label(self):
        if self.is_past:
            return "Completed"
        if not self.registration_open:
            return "Closed"
        if self.seats_left == 0:
            return "Full"
        if self.seats_left <= max(3, self.seat_limit // 10):
            return "Filling fast"
        return "Open"

    @property
    def status_class(self):
        return {
            "Completed": "secondary",
            "Closed": "dark",
            "Full": "danger",
            "Filling fast": "warning",
            "Open": "success",
        }[self.status_label]

    @property
    def can_register(self):
        return not self.is_past and self.registration_open and self.seats_left > 0


class Registration(models.Model):
    workshop = models.ForeignKey(Workshop, on_delete=models.CASCADE, related_name="registrations")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="workshop_registrations")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(fields=["workshop", "user"], name="unique_registration_per_user"),
        ]

    def __str__(self):
        return f"{self.user} -> {self.workshop}"

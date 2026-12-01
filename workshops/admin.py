from django.contrib import admin

from .models import Category, Registration, Workshop


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "icon", "color")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Workshop)
class WorkshopAdmin(admin.ModelAdmin):
    list_display = ("title", "speaker_name", "date", "start_time", "venue", "seat_limit", "category", "registration_open")
    list_filter = ("category", "registration_open", "date")
    search_fields = ("title", "speaker_name", "venue")
    date_hierarchy = "date"


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ("workshop", "user", "created_at")
    list_filter = ("workshop",)

from django.urls import path

from . import views

app_name = "workshops"

urlpatterns = [
    path("", views.workshop_list, name="list"),
    path("new/", views.WorkshopCreateView.as_view(), name="create"),
    path("manage/", views.workshop_manage, name="manage"),
    path("<int:pk>/", views.WorkshopDetailView.as_view(), name="detail"),
    path("<int:pk>/edit/", views.WorkshopUpdateView.as_view(), name="edit"),
    path("<int:pk>/delete/", views.WorkshopDeleteView.as_view(), name="delete"),
    path("<int:pk>/register/", views.register, name="register"),
    path("<int:pk>/cancel/", views.cancel_registration, name="cancel"),
]

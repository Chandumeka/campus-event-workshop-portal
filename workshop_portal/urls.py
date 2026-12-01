from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from workshops import views as workshop_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", workshop_views.home, name="home"),
    path("about/", workshop_views.about, name="about"),
    path("dashboard/", workshop_views.dashboard, name="dashboard"),
    path("accounts/", include("accounts.urls")),
    path("workshops/", include("workshops.urls")),
    path("proposals/", include("proposals.urls")),
]

# Serve uploaded media during local development only.
# On PythonAnywhere, media is served through the Web tab static-files mapping.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

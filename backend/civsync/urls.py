"""
API layer: root routes of the CivSync API.

Every module adds its routes in its own urls.py. All API routes start with /api/.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from .views import health

admin.site.site_header = "CivSync administration"
admin.site.site_title = "CivSync"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health, name="health"),
    path("api/", include("accounts.urls")),  # /api/auth/... and /api/notifications/...
    path("api/configuration/", include("configuration.urls")),
    path("api/reports/", include("reports.urls")),
    path("api/incidents/", include("incidents.urls")),
    path("api/tasks/", include("tasks.urls")),
    path("api/ai/", include("ai.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

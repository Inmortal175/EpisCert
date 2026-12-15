"""URLs raíz del proyecto."""
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.api.health import health
from apps.api.internal import issuance_job

urlpatterns = [
    path("api/v1/health", health, name="health"),
    # Vista de Django (no DRF): interna, fuera del contrato público (RN-09.19).
    path("api/v1/internal/issuance-jobs", issuance_job, name="issuance-job"),
    path("admin/", admin.site.urls),
    path("api/v1/", include("apps.api.urls")),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/v1/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="docs",
    ),
]

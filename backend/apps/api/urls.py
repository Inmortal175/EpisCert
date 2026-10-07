"""API v1 URLs (admin)."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.api.views.audit import AuditLogViewSet
from apps.api.views.auth import LoginView, LogoutView, MeView, RefreshView
from apps.api.views.certificate import CertificateViewSet
from apps.api.views.certificate_type import CertificateTypeViewSet
from apps.api.views.email_settings import EmailSettingsTestView, EmailSettingsView
from apps.api.views.enrollment import EnrollmentViewSet
from apps.api.views.public import PublicVerifyByDniView, PublicVerifyByTokenView
from apps.api.views.template import TemplateVersionViewSet, TemplateViewSet

router = DefaultRouter(trailing_slash=False)
router.register("certificate-types", CertificateTypeViewSet, basename="certificate-type")
router.register("enrollments", EnrollmentViewSet, basename="enrollment")
router.register("templates", TemplateViewSet, basename="template")
router.register("template-versions", TemplateVersionViewSet, basename="template-version")
router.register("certificates", CertificateViewSet, basename="certificate")
router.register("audit-logs", AuditLogViewSet, basename="audit-log")

urlpatterns = [
    path("auth/login", LoginView.as_view(), name="auth-login"),
    path("auth/refresh", RefreshView.as_view(), name="auth-refresh"),
    path("auth/logout", LogoutView.as_view(), name="auth-logout"),
    path("auth/me", MeView.as_view(), name="auth-me"),
    path("email-settings", EmailSettingsView.as_view(), name="email-settings"),
    path(
        "email-settings/test",
        EmailSettingsTestView.as_view(),
        name="email-settings-test",
    ),
    path(
        "public/verify",
        PublicVerifyByDniView.as_view(),
        name="public-verify-dni",
    ),
    path(
        "public/verify/<str:token>",
        PublicVerifyByTokenView.as_view(),
        name="public-verify-token",
    ),
    path("", include(router.urls)),
]

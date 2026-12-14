"""API v1 URLs (admin)."""
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.api.views.asset import AssetViewSet
from apps.api.views.audit import AuditLogViewSet
from apps.api.views.auth import LoginView, LogoutView, MeView, RefreshView
from apps.api.views.certificate import CertificateViewSet
from apps.api.views.certificate_type import CertificateTypeViewSet
from apps.api.views.email_log import EmailLogViewSet
from apps.api.views.email_settings import EmailSettingsTestView, EmailSettingsView
from apps.api.views.enrollment import EnrollmentViewSet
from apps.api.views.institution_settings import (
    InstitutionEmailPreviewView,
    InstitutionSettingsView,
    PublicInstitutionSettingsView,
)
from apps.api.views.issuance_order import (
    OrderDetailView,
    OrderListCreateView,
    OrderPdfView,
    OrderSignatureUploadView,
    OrderVoidView,
    SignerDetailView,
    SignerListCreateView,
    SigningSettingsView,
)
from apps.api.views.person import PersonViewSet
from apps.api.views.public import (
    PublicCertificateDownloadView,
    PublicOrderDownloadView,
    PublicVerifyByDniView,
    PublicVerifyByTokenView,
)
from apps.api.views.template import TemplateVersionViewSet, TemplateViewSet
from apps.api.views.theme_settings import (
    PublicThemeLogoView,
    PublicThemeSettingsView,
    ThemeSettingsView,
)

router = DefaultRouter(trailing_slash=False)
router.register("certificate-types", CertificateTypeViewSet, basename="certificate-type")
router.register("assets", AssetViewSet, basename="asset")
router.register("enrollments", EnrollmentViewSet, basename="enrollment")
router.register("persons", PersonViewSet, basename="person")
router.register("templates", TemplateViewSet, basename="template")
router.register("template-versions", TemplateVersionViewSet, basename="template-version")
router.register("certificates", CertificateViewSet, basename="certificate")
router.register("audit-logs", AuditLogViewSet, basename="audit-log")
router.register("email-logs", EmailLogViewSet, basename="email-log")

urlpatterns = [
    path("signers", SignerListCreateView.as_view(), name="signer-list"),
    path("signers/<str:dni>", SignerDetailView.as_view(), name="signer-detail"),
    path("issuance-orders", OrderListCreateView.as_view(), name="issuance-order-list"),
    path("issuance-orders/<uuid:order_id>", OrderDetailView.as_view(), name="issuance-order-detail"),
    path("issuance-orders/<uuid:order_id>/pdf", OrderPdfView.as_view(), name="issuance-order-pdf"),
    path(
        "issuance-orders/<uuid:order_id>/signatures",
        OrderSignatureUploadView.as_view(),
        name="issuance-order-signatures",
    ),
    path("issuance-orders/<uuid:order_id>/void", OrderVoidView.as_view(), name="issuance-order-void"),
    path("signing-settings", SigningSettingsView.as_view(), name="signing-settings"),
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
    path("theme-settings", ThemeSettingsView.as_view(), name="theme-settings"),
    path("institution-settings", InstitutionSettingsView.as_view(), name="institution-settings"),
    path(
        "institution-settings/preview",
        InstitutionEmailPreviewView.as_view(),
        name="institution-settings-preview",
    ),
    path(
        "public/institution-settings",
        PublicInstitutionSettingsView.as_view(),
        name="public-institution-settings",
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
    path(
        "public/certificates/<str:token>/download",
        PublicCertificateDownloadView.as_view(),
        name="public-certificate-download",
    ),
    path(
        "public/certificates/<str:token>/order",
        PublicOrderDownloadView.as_view(),
        name="public-order-download",
    ),
    path(
        "public/theme-settings",
        PublicThemeSettingsView.as_view(),
        name="public-theme-settings",
    ),
    path(
        "public/theme-settings/logo",
        PublicThemeLogoView.as_view(),
        name="public-theme-logo",
    ),
    path("", include(router.urls)),
]

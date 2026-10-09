"""Muestra el último certificado E2E y lo valida a través del API real.

    docker exec cert_backend python manage.py shell -c \
        "exec(open('scripts/e2e_show_last.py').read())"
"""
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.persistence.models import (
    AuditLog,
    Certificate,
    CertificateRevocation,
)

certificate = Certificate.objects.order_by("-issued_at").first()
if certificate is None:
    raise SystemExit("No hay certificados en la BD de desarrollo.")

revocation = CertificateRevocation.objects.filter(
    certificate_id=certificate.id
).first()
token = certificate.verification_token.token
admin = get_user_model().objects.order_by("date_joined").first()

client = APIClient()
client.force_authenticate(user=admin)

listed = client.get("/api/v1/certificates", {"status": "revoked"})
detail = client.get(f"/api/v1/public/verify/{token}")
download = client.get(f"/api/v1/certificates/{certificate.id}/download")

listed_items = listed.json()
if isinstance(listed_items, dict):  # respuesta paginada {results: [...]}
    listed_items = listed_items.get("results", [])
match = next(
    (item for item in listed_items if item["id"] == str(certificate.id)), None
)
listed_status = match["status"] if match else None

print("=== Verificación vía API (misma vista/serializer/queryset) ===")
print(f"is_revoked (modelo)      : {certificate.is_revoked}")
print(f"revocation.reason        : {revocation.reason if revocation else None}")
print(f"revoked_by               : {revocation.revoked_by if revocation else None}")
print(
    f"GET /certificates?status : {listed.status_code} -> "
    f"{1 if match else 0} coincide(n) con status='{listed_status}'"
)
print(f"GET /public/verify/:tok  : {detail.status_code} -> {detail.json()}")
print(
    f"GET /certificates/:id/download : {download.status_code} "
    f"({len(download.content)} bytes)"
)
print(
    f"auditoría certificate_issued  : "
    f"{AuditLog.objects.filter(action='certificate_issued').count()}"
)
print(
    f"auditoría certificate_revoked : "
    f"{AuditLog.objects.filter(action='certificate_revoked').count()}"
)

"""Lista los certificados de la BD de desarrollo con su estado y URL de QR.

    docker exec cert_backend python manage.py shell -c \
        "exec(open('scripts/list_certificates.py').read())"
"""
from django.conf import settings

from apps.persistence.models import Certificate

print("PUBLIC_BASE_URL:", settings.PUBLIC_BASE_URL)
print("total:", Certificate.objects.count())
for certificate in Certificate.objects.order_by("issued_at"):
    person = certificate.person_enrollment.person
    status = "revocado" if certificate.is_revoked else "valido"
    token = certificate.verification_token.token
    print(f"dni={person.dni} estado={status} token={token[:12]}...")
    print(f"   qr_url={settings.PUBLIC_BASE_URL}/verify/{token}")

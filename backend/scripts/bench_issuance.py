"""Benchmark de emisión asíncrona (RNF-01, RNF-15).

Uso (contra una base de pruebas, nunca la real):
    python manage.py shell -c "from scripts.bench_issuance import run; run(batches=1, size=1000)"

Requiere una versión publicada y activa cuyo tipo tenga los campos `dni` y
`nombre`, y un worker en marcha.
"""
import logging
import time
import uuid

from apps.application.enrollment import EnrollmentService
from apps.application.issuance import IssuanceService
from apps.persistence.models import (
    CertificateType,
    Enrollment,
    Person,
    PersonEnrollment,
)

logger = logging.getLogger(__name__)


def run(*, batches: int, size: int, timeout: int = 1800) -> None:
    ctype = (
        CertificateType.objects.filter(
            active_version__isnull=False, field_definitions__key="nombre"
        )
        .filter(field_definitions__key="dni")
        .first()
    )
    if ctype is None:
        raise SystemExit("No hay un tipo con versión activa y campos dni/nombre.")

    seed = uuid.uuid4().int % 1000
    enrollments = []
    for batch in range(batches):
        enrollment = Enrollment.objects.create(certificate_type=ctype, name=f"Bench {uuid.uuid4()}")
        for row in range(size):
            dni = f"7{seed:03d}{batch:01d}{row:05d}"
            person, _ = Person.objects.get_or_create(dni=dni, defaults={"full_name": f"Bench {row}"})
            PersonEnrollment.objects.create(
                enrollment=enrollment,
                person=person,
                source_row=row + 1,
                row_data={"dni": dni, "nombre": person.full_name},
                status="pending",
            )
        EnrollmentService().mark_ready(enrollment.id)
        enrollments.append(enrollment.id)

    started = time.monotonic()
    for enrollment_id in enrollments:
        IssuanceService().request_issue(enrollment_id)
    while Enrollment.objects.filter(id__in=enrollments).exclude(status="issued").exists():
        if time.monotonic() - started > timeout:
            raise SystemExit("Tiempo agotado.")
        time.sleep(1)
    elapsed = time.monotonic() - started
    total = batches * size
    issued = PersonEnrollment.objects.filter(enrollment_id__in=enrollments, status="issued").count()
    logger.warning(
        "BENCH batches=%s total=%s issued=%s seconds=%.1f per_second=%.1f",
        batches, total, issued, elapsed, total / elapsed,
    )

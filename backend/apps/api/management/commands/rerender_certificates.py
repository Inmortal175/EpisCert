"""Regenerate existing certificate PDFs with the current renderer (RF-09, RN-09.9).

Ejecutable una vez tras actualizar el render para dejar el sistema consistente:
reconstruye cada PDF desde su `data_snapshot` + versión de plantilla (aplicando
el fondo de la plantilla) y reusa el mismo `VerificationToken`.
"""
from django.core.management.base import BaseCommand

from apps.application.issuance import IssuanceService
from apps.persistence.models import Certificate


class Command(BaseCommand):
    help = (
        "Regenera los PDFs de los certificados existentes desde su data_snapshot "
        "y su versión de plantilla (aplica el fondo, RN-09.9), reusando su token."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Solo lista los certificados sin regenerarlos.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        service = IssuanceService()
        queryset = Certificate.objects.select_related(
            "template_version", "verification_token", "person_enrollment"
        ).order_by("issued_at")

        regenerated = failed = 0
        for certificate in queryset.iterator():
            if dry_run:
                self.stdout.write(f"[dry-run] {certificate.id}")
                continue
            try:
                service.rerender(certificate)
                regenerated += 1
            except Exception as exc:  # noqa: BLE001 - report and continue
                failed += 1
                self.stderr.write(f"error {certificate.id}: {exc}")

        self.stdout.write(
            self.style.SUCCESS(f"regenerados={regenerated} errores={failed}")
        )

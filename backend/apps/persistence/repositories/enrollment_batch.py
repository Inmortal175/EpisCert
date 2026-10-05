from apps.persistence.models import EnrollmentBatch


class DjangoEnrollmentBatchRepository:
    """EnrollmentBatch repository backed by the Django ORM."""

    def get_by_file_sha256(self, file_sha256: str) -> EnrollmentBatch | None:
        return EnrollmentBatch.objects.filter(file_sha256=file_sha256).first()

    def create(
        self, *, file_uri: str, file_sha256: str, total_rows: int
    ) -> EnrollmentBatch:
        return EnrollmentBatch.objects.create(
            file_uri=file_uri,
            file_sha256=file_sha256,
            total_rows=total_rows,
        )

    def update_counters(
        self, batch: EnrollmentBatch, *, ok_rows: int, error_rows: int
    ) -> None:
        batch.ok_rows = ok_rows
        batch.error_rows = error_rows
        batch.save(update_fields=["ok_rows", "error_rows"])

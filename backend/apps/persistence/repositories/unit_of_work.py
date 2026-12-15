from django.db import transaction


class DjangoUnitOfWork:
    """Unit of work backed by `django.db.transaction`."""

    @property
    def defers_writes(self) -> bool:
        """En D1 las escrituras de un bloque no se leen hasta confirmarlo (ADR-029)."""
        return getattr(transaction.get_connection(), "defers_writes", False)

    def atomic(self):
        return transaction.atomic()

    def on_commit(self, callback) -> None:
        transaction.on_commit(callback)

from django.db import transaction


class DjangoUnitOfWork:
    """Unit of work backed by `django.db.transaction`."""

    def atomic(self):
        return transaction.atomic()

"""Invalidate the verification cache after admin changes commit (RN-11.12).

Any save/delete of an entity shown in public verification bumps the cache
generation once the transaction commits, so readers never repopulate the
cache with pre-commit data. `scan_count` uses `QuerySet.update()` and does
not trigger these signals (RN-12.7).
"""
from django.db import transaction
from django.db.models.signals import post_delete, post_save

from apps.application.registry import get_repository


def _invalidate(**_kwargs) -> None:
    transaction.on_commit(lambda: get_repository("verification_cache").invalidate_all())


def connect_invalidation_signals() -> None:
    from apps.persistence.models import (
        Certificate,
        CertificateRevocation,
        CertificateType,
        Person,
        Template,
        TemplateVersion,
        VerificationToken,
    )

    for model in (
        Certificate,
        CertificateRevocation,
        CertificateType,
        Person,
        Template,
        TemplateVersion,
        VerificationToken,
    ):
        label = model.__name__
        post_save.connect(_invalidate, sender=model, dispatch_uid=f"verif-save-{label}")
        post_delete.connect(_invalidate, sender=model, dispatch_uid=f"verif-del-{label}")

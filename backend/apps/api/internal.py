"""Endpoint interno que llama el consumidor de la cola (RN-09.19..RN-09.21).

No usa la sesión del usuario: se autentica con `X-Queue-Secret`. Es distinto de
`X-Edge-Secret` porque el frontend añade ese a todo lo que reenvía.
"""
import hmac
import json
import logging
import uuid

from django.conf import settings
from django.core.cache import cache
from django.db import InterfaceError, OperationalError
from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from apps.application.issuance import IssuanceService
from apps.application.issuance.lock import issuance_lock
from apps.domain.exceptions import DomainError

logger = logging.getLogger(__name__)


def _problem(status: int, code: str, detail: str) -> JsonResponse:
    return JsonResponse(
        {"title": detail, "status": status, "detail": detail, "code": code},
        status=status,
        content_type="application/problem+json",
    )


@csrf_exempt
@require_POST
def issuance_job(request: HttpRequest) -> JsonResponse:
    expected = settings.QUEUE_SECRET
    if not expected:
        return _problem(404, "not_found", "Recurso no encontrado.")
    presented = request.META.get("HTTP_X_QUEUE_SECRET", "")
    if not hmac.compare_digest(presented.encode(), expected.encode()):
        return _problem(403, "queue_forbidden", "Acceso no permitido.")
    try:
        enrollment_id = uuid.UUID(json.loads(request.body)["enrollment_id"])
    except (ValueError, KeyError, TypeError, AttributeError):
        return _problem(400, "invalid_job", "Mensaje de emisión inválido.")

    service = IssuanceService()
    try:
        with issuance_lock(
            cache, enrollment_id, settings.ISSUANCE_CHUNK_LOCK_SECONDS
        ) as acquired:
            if not acquired:
                return JsonResponse({"status": "locked"}, status=409)
            result, remaining = service.process_chunk(
                enrollment_id, settings.ISSUANCE_CHUNK_SIZE
            )
        # Fuera del bloqueo: el siguiente mensaje puede llegar de inmediato.
        if remaining:
            service.continue_batch(enrollment_id)
    except DomainError as exc:
        logger.error("issuance job rejected for %s: %s", enrollment_id, exc.code)
        return JsonResponse({"status": "rejected", "code": exc.code})
    except (OSError, OperationalError, InterfaceError):
        logger.exception("issuance job failed for %s", enrollment_id)
        return _problem(503, "issuance_unavailable", "La emisión no está disponible.")
    return JsonResponse(
        {
            "status": "pending" if remaining else "done",
            "issued": result.issued,
            "errors": result.errors,
            "skipped": result.skipped,
            "remaining": remaining,
        }
    )

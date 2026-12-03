"""RFC 7807 (`application/problem+json`) exception handler."""
import logging
import math
import uuid

from rest_framework import status
from rest_framework.exceptions import Throttled, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from apps.api.net import client_ip
from apps.application.registry import get_repository
from apps.domain.exceptions import DomainError

logger = logging.getLogger(__name__)

DOMAIN_ERROR_STATUS: dict[str, int] = {
    "not_found": status.HTTP_404_NOT_FOUND,
    "template_not_published": status.HTTP_409_CONFLICT,
    "enrollment_not_ready": status.HTTP_409_CONFLICT,
    "enrollment_not_issuing": status.HTTP_409_CONFLICT,
    "no_published_template": status.HTTP_409_CONFLICT,
    "no_published_version": status.HTTP_409_CONFLICT,
    "version_already_published": status.HTTP_409_CONFLICT,
    "version_not_published": status.HTTP_409_CONFLICT,
    "template_has_no_placements": status.HTTP_409_CONFLICT,
    "immutable_after_publish": status.HTTP_409_CONFLICT,
    "already_revoked": status.HTTP_409_CONFLICT,
    "participant_not_error": status.HTTP_409_CONFLICT,
    "dni_already_exists": status.HTTP_409_CONFLICT,
    "type_has_issuances": status.HTTP_409_CONFLICT,
    "no_qr_placement": status.HTTP_409_CONFLICT,
    "duplicate_code": status.HTTP_409_CONFLICT,
    "duplicate_field_key": status.HTTP_409_CONFLICT,
    "enrollment_has_no_published_template": status.HTTP_409_CONFLICT,
    "enrollment_has_no_pending_person_enrollments": status.HTTP_409_CONFLICT,
    "email_not_configured": status.HTTP_409_CONFLICT,
    "token_not_found": status.HTTP_404_NOT_FOUND,
    "token_expired": status.HTTP_410_GONE,
    "invalid_file_format": status.HTTP_400_BAD_REQUEST,
    "pdf_has_javascript": status.HTTP_400_BAD_REQUEST,
    "font_not_allowed": status.HTTP_400_BAD_REQUEST,
    "dni_ausente": status.HTTP_400_BAD_REQUEST,
    "invalid_dni": status.HTTP_400_BAD_REQUEST,
    "required_field_missing": status.HTTP_400_BAD_REQUEST,
    "enrollment_not_editable": status.HTTP_409_CONFLICT,
    "enrollment_locked": status.HTTP_409_CONFLICT,
    "participant_locked": status.HTTP_409_CONFLICT,
    "field_has_placements": status.HTTP_409_CONFLICT,
    "duplicate_participant": status.HTTP_409_CONFLICT,
    "certificate_type_has_no_fields": status.HTTP_409_CONFLICT,
    "invalid_snapshot": status.HTTP_500_INTERNAL_SERVER_ERROR,
    "snapshot_schema_missing": status.HTTP_500_INTERNAL_SERVER_ERROR,
}

DOMAIN_ERROR_DETAIL: dict[str, str] = {
    "not_found": "El recurso solicitado no existe.",
    "template_not_published": "La versión de plantilla no está publicada.",
    "enrollment_not_ready": "El Enrollment debe estar en estado 'ready' para emitir.",
    "enrollment_not_issuing": "El Enrollment debe estar en estado 'issuing' para emitir.",
    "no_published_template": "No existe una versión de plantilla publicada.",
    "no_published_version": "No existe una versión publicada de la plantilla.",
    "version_already_published": "La versión de plantilla ya está publicada.",
    "version_not_published": "La versión de plantilla no está publicada.",
    "template_has_no_placements": "La plantilla no tiene placements.",
    "immutable_after_publish": "La versión está publicada y es inmutable.",
    "already_revoked": "El certificado ya está revocado.",
    "participant_not_error": "Solo se pueden reintentar participantes con error.",
    "dni_already_exists": "El DNI ya pertenece a otra persona.",
    "type_has_issuances": "No se puede eliminar un tipo con emisiones.",
    "no_qr_placement": "La plantilla no define un placement para el QR.",
    "duplicate_code": "Ya existe un tipo de certificado con ese código.",
    "duplicate_field_key": "Ya existe un campo con esa clave en el tipo.",
    "enrollment_has_no_published_template": "No hay una plantilla publicada para el tipo del Enrollment.",
    "enrollment_has_no_pending_person_enrollments": "No hay inscripciones pendientes para marcar el Enrollment como listo.",
    "email_not_configured": "La configuración SMTP no está completa.",
    "token_not_found": "Certificado no encontrado.",
    "token_expired": "El enlace de verificación ya no está disponible.",
    "invalid_file_format": "El archivo no es un PDF válido.",
    "pdf_has_javascript": "El PDF contiene JavaScript y no está permitido.",
    "font_not_allowed": "La fuente seleccionada no está permitida.",
    "dni_ausente": "El DNI es obligatorio.",
    "invalid_dni": "El DNI no tiene un formato válido.",
    "required_field_missing": "Falta un campo obligatorio del participante.",
    "enrollment_not_editable": "Solo se pueden agregar participantes en una promoción en borrador, lista o emitida (no durante la emisión ni archivada).",
    "enrollment_locked": "No se puede cambiar la fecha de emisión de una promoción ya emitida.",
    "participant_locked": "No se pueden editar los datos de un participante ya emitido u omitido.",
    "field_has_placements": "No se puede eliminar un campo que está usado en una plantilla.",
    "duplicate_participant": "El participante ya está inscrito en esta promoción.",
    "certificate_type_has_no_fields": "El tipo de certificado no tiene campos definidos; defínelos antes de cargar participantes.",
    "invalid_snapshot": "No se pudo preparar los datos del certificado.",
    "snapshot_schema_missing": "No se pudo preparar los datos del certificado.",
}

_TITLES = {
    400: "Solicitud inválida",
    401: "No autenticado",
    403: "Sin permisos",
    404: "No encontrado",
    409: "Conflicto con el estado actual",
    410: "Recurso ya no disponible",
    429: "Demasiadas solicitudes",
}


def problem_response(request, *, status_code, code, detail, errors=None):
    trace_id = (request.META.get("HTTP_X_TRACE_ID") if request else None) or str(
        uuid.uuid4()
    )
    body = {
        "type": f"https://docs.example/errors/{code}",
        "title": _TITLES.get(status_code, "Error"),
        "status": status_code,
        "detail": detail,
        "code": code,
        "trace_id": trace_id,
    }
    if errors:
        body["errors"] = errors
    response = Response(
        body, status=status_code, content_type="application/problem+json"
    )
    response["X-Trace-Id"] = trace_id
    return response


def _rate_limited_response(request, exc):
    _record_rate_limited(request)
    response = problem_response(
        request,
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        code="throttled",
        detail="Demasiadas solicitudes. Intente de nuevo más tarde.",
    )
    wait = getattr(exc, "wait", None)
    if wait is not None:
        response["Retry-After"] = str(int(math.ceil(wait)))
    return response


def _record_rate_limited(request) -> None:
    """Audit a blocked public request (RF-14, RNF-25).

    Best-effort: a failing audit write must not turn a 429 into a 500.
    """
    if request is None:
        return
    try:
        get_repository("audit_log").create(
            action="verify_rate_limited",
            entity_type="RateLimit",
            entity_id=None,
            metadata={
                "ip": client_ip(request),
                "endpoint": request.path,
                "result": "rate_limited",
            },
        )
    except Exception:  # noqa: BLE001 - audit must never break the response
        logger.warning("could not record rate-limited audit log", exc_info=True)


def problem_json_exception_handler(exc, context):
    request = context.get("request")

    if isinstance(exc, DomainError):
        status_code = DOMAIN_ERROR_STATUS.get(exc.code)
        if status_code is None:
            logger.warning("unmapped domain error code: %s", exc.code)
            status_code = status.HTTP_400_BAD_REQUEST
        # Los códigos sin texto fijo (p. ej. validación de identidad institucional) llevan su mensaje en español.
        detail = DOMAIN_ERROR_DETAIL.get(exc.code) or exc.message or "Ocurrió un error de dominio."
        return problem_response(
            request, status_code=status_code, code=exc.code, detail=detail
        )

    if isinstance(exc, ValidationError):
        errors = [
            {
                "field": key,
                "code": "invalid",
                "message": " ".join(str(item) for item in value),
            }
            for key, value in exc.detail.items()
        ]
        return problem_response(
            request,
            status_code=status.HTTP_400_BAD_REQUEST,
            code="validation_error",
            detail="Los datos enviados son inválidos.",
            errors=errors,
        )

    if isinstance(exc, Throttled):
        return _rate_limited_response(request, exc)

    response = drf_exception_handler(exc, context)
    if response is None:
        logger.exception("unhandled exception")
        return problem_response(
            request,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="internal_error",
            detail="Ocurrió un error interno.",
        )

    status_code = response.status_code
    if status_code == 401:
        code, detail = "not_authenticated", "Se requieren credenciales válidas."
    elif status_code == 403:
        code, detail = "forbidden", "No tiene permisos para esta acción."
    elif status_code == 404:
        code, detail = "not_found", "El recurso solicitado no existe."
    elif status_code == 429:
        code, detail = "throttled", "Demasiadas solicitudes."
    else:
        code, detail = "error", "No se pudo procesar la solicitud."
    return problem_response(
        request, status_code=status_code, code=code, detail=detail
    )

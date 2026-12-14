"""Detección de JavaScript en PDFs sin falsos positivos (RN-06.5, RN-26.12, RNF-31).

Un escaneo ingenuo de `/JS` o `/AA` rechaza PDFs legítimos cuyos flujos comprimidos contienen
esos bytes por azar (la orden de emisión lleva sal y códigos aleatorios). Se inspecciona el
modelo de objetos: `/Names`, `/OpenAction`, `/AA`, campos de AcroForm y acciones de páginas y
anotaciones. El literal `/JavaScript` se sigue tomando como indicio explícito.
"""
import io
import logging

from pypdf import PdfReader

logger = logging.getLogger(__name__)

_MAX_DEPTH = 8


def pdf_has_javascript(pdf_bytes: bytes) -> bool:
    if b"/JavaScript" in pdf_bytes:
        return True
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        root = reader.trailer.get("/Root")
        if root is None:
            return False
        root = _resolve(root)
        if _has_js_names(root):
            return True
        if _has_js_action(root.get("/OpenAction")) or _has_js_action(root.get("/AA")):
            return True
        acro = root.get("/AcroForm")
        if acro is not None:
            for field in _resolve(acro).get("/Fields", []) or []:
                if _has_js_action(field):
                    return True
        for page in reader.pages:
            if _has_js_action(page.get("/AA")):
                return True
            for annot in page.get("/Annots", []) or []:
                if _has_js_action(annot):
                    return True
    except Exception as exc:  # noqa: BLE001 - un PDF malformado se rechaza por seguridad
        logger.info("PDF no analizable al buscar JavaScript: %s", type(exc).__name__)
        return True
    return False


def _resolve(obj):
    """Sigue referencias indirectas; se detiene cuando `get_object()` ya no cambia el objeto."""
    for _ in range(_MAX_DEPTH):
        getter = getattr(obj, "get_object", None)
        if getter is None:
            break
        resolved = getter()
        if resolved is obj:
            break
        obj = resolved
    return obj


def _has_js_names(root) -> bool:
    names = root.get("/Names")
    if names is None:
        return False
    return "/JavaScript" in _resolve(names)


def _has_js_action(obj, depth: int = 0) -> bool:
    if obj is None or depth > _MAX_DEPTH:
        return False
    obj = _resolve(obj)
    if isinstance(obj, dict):
        if obj.get("/S") == "/JavaScript" or "/JS" in obj:
            return True
        return any(
            key in obj and _has_js_action(obj.get(key), depth + 1)
            for key in ("/Next", "/A", "/OpenAction", "/AA")
        )
    if isinstance(obj, (list, tuple)):
        return any(_has_js_action(item, depth + 1) for item in obj)
    return False


_SENSITIVE_SIGNATURE_KEYS = ("/Location", "/ContactInfo")


def signature_has_sensitive_metadata(pdf_bytes: bytes) -> bool:
    """True si alguna firma declara lugar o contacto del firmante (RN-26.28).

    Esos datos viajan dentro del PDF firmado y no se pueden quitar sin invalidar la firma:
    si existen, el PDF no se ofrece públicamente. Un PDF no analizable se trata como sensible.
    """
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        root = reader.trailer.get("/Root")
        if root is None:
            return False
        acro = _resolve(root).get("/AcroForm")
        if acro is None:
            return False
        for field in _resolve(acro).get("/Fields", []) or []:
            value = _resolve(field).get("/V")
            if value is None:
                continue
            value = _resolve(value)
            if not isinstance(value, dict):
                continue
            for key in _SENSITIVE_SIGNATURE_KEYS:
                if str(_resolve(value.get(key, "")) or "").strip():
                    return True
    except Exception as exc:  # noqa: BLE001 - ante la duda no se publica
        logger.info("PDF no analizable al revisar metadatos de firma: %s", type(exc).__name__)
        return True
    return False

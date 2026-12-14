"""PDF de la orden de emisión (RF-26, RN-26.3, RNF-03, RNF-31). Pruebas puras, sin Django."""
import hashlib
import io
from dataclasses import replace
from datetime import date

import pytest
from pypdf import PdfReader

from apps.domain.exceptions import DomainError
from apps.domain.signing.order_pdf import (
    PAGE_HEIGHT_PT,
    PAGE_WIDTH_PT,
    OrderPdfContent,
    OrderPdfSlot,
    render_issuance_order_pdf,
    slot_boxes,
)

ROOT = "ab" * 32
TEMPLATE_SHA = "cd" * 32


def _content(**overrides) -> OrderPdfContent:
    base = {
        "entity_name": "Universidad Nacional de San Cristóbal de Huamanga",
        "order_code": "OE-2026-0001",
        "enrollment_name": "Promoción 2026-II",
        "certificate_type_name": "Curso de Ofimática",
        "template_version_id": "01a27171-3043-70c8-a10c-ac21aa2763d3",
        "template_version_sha256": TEMPLATE_SHA,
        "participants_count": 120,
        "data_root": ROOT,
        "created_on": date(2026, 12, 13),
        "slots": (
            OrderPdfSlot(number=1, role="Director"),
            OrderPdfSlot(number=2, role="Decano", designated_name="Luis Soto"),
        ),
    }
    base.update(overrides)
    return OrderPdfContent(**base)


def _text(pdf: bytes) -> str:
    reader = PdfReader(io.BytesIO(pdf))
    return "\n".join(page.extract_text() for page in reader.pages)


def _flat(pdf: bytes) -> str:
    """Texto sin saltos ni espacios, para comprobar contenido aunque el PDF parta líneas."""
    return "".join(_text(pdf).split())


# --- Determinismo (RNF-03) ---------------------------------------------------------------


@pytest.mark.rf("RF-26")
@pytest.mark.rnf("RNF-03")
def test_render_is_byte_identical_for_the_same_content():
    first = render_issuance_order_pdf(_content())
    second = render_issuance_order_pdf(_content())
    assert hashlib.sha256(first).digest() == hashlib.sha256(second).digest()


@pytest.mark.rf("RF-26")
@pytest.mark.rnf("RNF-03")
@pytest.mark.parametrize(
    "overrides",
    [
        {"data_root": "12" * 32},
        {"participants_count": 121},
        {"order_code": "OE-2026-0002"},
        {"created_on": date(2026, 12, 14)},
        {"slots": (OrderPdfSlot(number=1, role="Rector"),)},
    ],
    ids=["root", "count", "code", "date", "slots"],
)
def test_render_changes_when_any_committed_value_changes(overrides):
    assert render_issuance_order_pdf(_content()) != render_issuance_order_pdf(_content(**overrides))


@pytest.mark.rf("RF-26")
@pytest.mark.rnf("RNF-03")
def test_render_uses_fixed_creation_date_and_the_entity_as_author():
    info = PdfReader(io.BytesIO(render_issuance_order_pdf(_content()))).metadata
    assert info["/CreationDate"] == "D:20000101000000+00'00'"
    assert info["/Author"] == "Universidad Nacional de San Cristóbal de Huamanga"
    assert "OE-2026-0001" in info["/Title"]


# --- Forma del documento -----------------------------------------------------------------


@pytest.mark.rf("RF-26")
def test_render_produces_a_single_a4_page():
    reader = PdfReader(io.BytesIO(render_issuance_order_pdf(_content())))
    assert len(reader.pages) == 1
    box = reader.pages[0].mediabox
    assert (round(float(box.width), 1), round(float(box.height), 1)) == (595.3, 841.9)
    assert (PAGE_WIDTH_PT, PAGE_HEIGHT_PT) == (pytest.approx(595.2756), pytest.approx(841.8898))


@pytest.mark.rf("RF-26")
def test_render_ends_with_eof_marker_so_signatures_can_be_appended():
    pdf = render_issuance_order_pdf(_content())
    assert pdf.startswith(b"%PDF-")
    assert pdf.rstrip().endswith(b"%%EOF")


@pytest.mark.rf("RF-26")
@pytest.mark.rnf("RNF-31")
@pytest.mark.parametrize("marker", [b"/JS", b"/JavaScript", b"/OpenAction", b"/AA", b"/Launch"])
def test_render_has_no_scripts_or_automatic_actions(marker):
    assert marker not in render_issuance_order_pdf(_content())


# --- Contenido (RN-26.3) -----------------------------------------------------------------


@pytest.mark.rf("RF-26")
def test_render_shows_the_data_that_the_signature_commits_to():
    flat = _flat(render_issuance_order_pdf(_content()))
    for expected in (
        "OE-2026-0001",
        "UniversidadNacionaldeSanCristóbaldeHuamanga",
        "Promoción2026-II",
        "CursodeOfimática",
        "01a27171-3043-70c8-a10c-ac21aa2763d3",
        TEMPLATE_SHA,
        "120",
        ROOT,
        "13/12/2026",
    ):
        assert expected in flat


@pytest.mark.rf("RF-26")
def test_render_lists_each_signature_slot_with_role_and_designated_signer():
    flat = _flat(render_issuance_order_pdf(_content()))
    assert "Firma1" in flat and "Director" in flat
    assert "Firma2" in flat and "Decano" in flat and "LuisSoto" in flat
    assert "Firma3" not in flat


@pytest.mark.rf("RF-26")
def test_render_states_how_many_signatures_are_required():
    assert "2firmas" in _flat(render_issuance_order_pdf(_content()))
    one = render_issuance_order_pdf(_content(slots=(OrderPdfSlot(number=1),)))
    assert "1firma" in _flat(one)


@pytest.mark.rf("RF-26")
def test_render_wraps_long_text_and_keeps_one_page():
    long_role = "Director General de la Oficina Central de Asuntos Académicos y Registro " * 2
    content = _content(
        entity_name="Universidad " * 12,
        enrollment_name="Promoción muy extensa " * 8,
        certificate_type_name="Programa de especialización " * 6,
        slots=tuple(OrderPdfSlot(number=i, role=long_role) for i in range(1, 5)),
    )
    reader = PdfReader(io.BytesIO(render_issuance_order_pdf(content)))
    assert len(reader.pages) == 1


@pytest.mark.rf("RF-26")
def test_render_replaces_characters_the_standard_font_cannot_draw():
    pdf = render_issuance_order_pdf(_content(entity_name="Escuela Ōtaki 日本"))
    assert "Escuela" in _text(pdf)


# --- Geometría de los espacios de firma --------------------------------------------------


@pytest.mark.rf("RF-26")
@pytest.mark.parametrize("count", [1, 2, 3, 4])
def test_slot_boxes_fit_on_the_page_and_never_overlap(count):
    boxes = slot_boxes(count)
    assert len(boxes) == count
    for x, y, w, h in boxes:
        assert x >= 36 and y >= 36
        assert x + w <= PAGE_WIDTH_PT - 36 and y + h <= PAGE_HEIGHT_PT - 36
    for i, a in enumerate(boxes):
        for b in boxes[i + 1 :]:
            separated_x = a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0]
            separated_y = a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1]
            assert separated_x or separated_y


@pytest.mark.rf("RF-26")
@pytest.mark.parametrize("count", [0, 5])
def test_slot_boxes_rejects_counts_outside_one_to_four(count):
    with pytest.raises(DomainError) as exc:
        slot_boxes(count)
    assert exc.value.code == "invalid_required_signatures"


# --- Validación --------------------------------------------------------------------------


@pytest.mark.rf("RF-26")
@pytest.mark.parametrize("count", [0, 5])
def test_render_rejects_slot_counts_outside_one_to_four(count):
    slots = tuple(OrderPdfSlot(number=i) for i in range(1, count + 1))
    with pytest.raises(DomainError) as exc:
        render_issuance_order_pdf(_content(slots=slots))
    assert exc.value.code == "invalid_required_signatures"


@pytest.mark.rf("RF-26")
def test_render_rejects_slots_that_are_not_numbered_one_to_n():
    with pytest.raises(DomainError) as exc:
        render_issuance_order_pdf(
            _content(slots=(OrderPdfSlot(number=1), OrderPdfSlot(number=3)))
        )
    assert exc.value.code == "invalid_signature_slots"


@pytest.mark.rf("RF-26")
@pytest.mark.parametrize("root", ["", "xyz", "AB" * 32, "ab" * 31])
def test_render_rejects_a_malformed_data_root(root):
    with pytest.raises(DomainError) as exc:
        render_issuance_order_pdf(_content(data_root=root))
    assert exc.value.code == "invalid_data_root"


@pytest.mark.rf("RF-26")
def test_render_rejects_a_malformed_template_hash_and_empty_participants():
    with pytest.raises(DomainError) as exc:
        render_issuance_order_pdf(_content(template_version_sha256="no-es-hex"))
    assert exc.value.code == "invalid_template_hash"
    with pytest.raises(DomainError) as exc:
        render_issuance_order_pdf(_content(participants_count=0))
    assert exc.value.code == "invalid_participants_count"


@pytest.mark.rf("RF-26")
def test_render_rejects_blank_code_or_certificate_type():
    for field in ("order_code", "certificate_type_name", "enrollment_name"):
        with pytest.raises(DomainError) as exc:
            render_issuance_order_pdf(replace(_content(), **{field: "   "}))
        assert exc.value.code == "invalid_order_content"

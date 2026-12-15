"""Enforcement de invariantes en la base de datos (triggers y CHECKs).

Los triggers SQL no pueden testearse con el ORM: Django intercepta en
`Model.save()` y lanza `DomainError` antes de llegar a PostgreSQL. Estos
tests usan SQL crudo con `cursor.execute()` para garantizar que los
triggers (INV-01, INV-09) y los CHECKs (INV-03) existen y funcionan.
"""
import uuid

import pytest
from django.db import DatabaseError, connection, models

pytestmark = pytest.mark.django_db


def _make_type(code):
    from apps.persistence.models import CertificateType

    return CertificateType.objects.create(code=code, name=code)


def _make_template(certificate_type):
    from apps.persistence.models import Template

    return Template.objects.create(certificate_type=certificate_type, name="T")


def _make_version(template, number=1):
    from apps.persistence.models import TemplateVersion

    return TemplateVersion.objects.create(
        template=template,
        version=number,
        pdf_uri="s3://x.pdf",
        pdf_sha256="0" * 64,
        page_count=1,
        width_pt=595.0,
        height_pt=842.0,
        pdf_presigned=False,
    )


def _make_field(certificate_type, key="nombre"):
    from apps.persistence.models import FieldDefinition

    return FieldDefinition.objects.create(
        certificate_type=certificate_type,
        key=key,
        label=key,
        source="person",
        source_path="full_name",
        data_type="text",
        required=True,
    )


def _db_id(value):
    """UUID tal como lo guarda el motor: nativo en PostgreSQL, sin guiones en SQLite."""
    return models.UUIDField().get_db_prep_value(value, connection)


def _raw(sql, params=None):
    with connection.cursor() as cursor:
        cursor.execute(sql, params or [])


@pytest.fixture
def published_placement():
    from apps.persistence.models import FieldPlacement

    ctype = _make_type("PY")
    version = _make_version(_make_template(ctype))
    field = _make_field(ctype)
    placement = FieldPlacement.objects.create(
        template_version=version,
        field_definition=field,
        page=1,
        x_ratio=0.1,
        y_ratio=0.2,
        w_ratio=0.4,
        h_ratio=0.05,
    )
    version.publish()
    return {"placement": placement}


@pytest.fixture
def published_paragraph_format():
    from apps.persistence.models import FieldPlacement, ParagraphFormat

    ctype = _make_type("PY")
    version = _make_version(_make_template(ctype))
    field = _make_field(ctype)
    placement = FieldPlacement.objects.create(
        template_version=version,
        field_definition=field,
        page=1,
        x_ratio=0.1,
        y_ratio=0.2,
        w_ratio=0.4,
        h_ratio=0.05,
    )
    paragraph_format = ParagraphFormat.objects.create(field_placement=placement)
    version.publish()
    return {"paragraph_format": paragraph_format}


@pytest.fixture
def published_image_placement():
    from apps.persistence.models import Asset, ImagePlacement

    ctype = _make_type("PY")
    version = _make_version(_make_template(ctype))
    asset = Asset.objects.create(
        kind="signature", uri="s3://sig.png", sha256="0" * 64, mime="image/png"
    )
    image_placement = ImagePlacement.objects.create(
        template_version=version,
        asset=asset,
        page=1,
        x_ratio=0.1,
        y_ratio=0.2,
        w_ratio=0.4,
        h_ratio=0.05,
    )
    version.publish()
    return {"image_placement": image_placement}


@pytest.mark.rf("RF-08")
@pytest.mark.inv("INV-01")
def test_raw_update_field_placement_on_published_version_rejected(published_placement):
    placement = published_placement["placement"]
    with pytest.raises(DatabaseError, match="immutable_after_publish"):
        _raw(
            "UPDATE field_placement SET x_ratio = 0.5 WHERE id = %s",
            [_db_id(placement.id)],
        )


@pytest.mark.rf("RF-08")
@pytest.mark.inv("INV-01")
def test_raw_delete_field_placement_on_published_version_rejected(published_placement):
    placement = published_placement["placement"]
    with pytest.raises(DatabaseError, match="immutable_after_publish"):
        _raw("DELETE FROM field_placement WHERE id = %s", [_db_id(placement.id)])


@pytest.mark.rf("RF-06")
@pytest.mark.inv("INV-09")
def test_raw_insert_placement_with_wrong_certificate_type_rejected():
    py = _make_type("PY")
    java = _make_type("JAVA")
    version = _make_version(_make_template(py))
    java_field = _make_field(java, key="horas_java")
    with pytest.raises(DatabaseError, match="field_definition_wrong_type"):
        _raw(
            "INSERT INTO field_placement "
            "(id, template_version_id, field_definition_id, page, "
            " x_ratio, y_ratio, w_ratio, h_ratio, z_index, rotation) "
            "VALUES (%s, %s, %s, 1, 0.1, 0.2, 0.4, 0.05, 0, 0)",
            [_db_id(uuid.uuid4()), _db_id(version.id), _db_id(java_field.id)],
        )


@pytest.mark.rf("RF-06")
@pytest.mark.inv("INV-03")
def test_raw_insert_placement_exceeding_canvas_rejected():
    ctype = _make_type("PY")
    version = _make_version(_make_template(ctype))
    field = _make_field(ctype)
    with pytest.raises(DatabaseError, match="ck_field_placement_exceeds_canvas"):
        _raw(
            "INSERT INTO field_placement "
            "(id, template_version_id, field_definition_id, page, "
            " x_ratio, y_ratio, w_ratio, h_ratio, z_index, rotation) "
            "VALUES (%s, %s, %s, 1, 0.8, 0.1, 0.3, 0.1, 0, 0)",
            [_db_id(uuid.uuid4()), _db_id(version.id), _db_id(field.id)],
        )


@pytest.mark.rf("RF-08")
@pytest.mark.inv("INV-01")
def test_raw_update_paragraph_format_on_published_version_rejected(
    published_paragraph_format,
):
    paragraph_format = published_paragraph_format["paragraph_format"]
    with pytest.raises(DatabaseError, match="immutable_after_publish"):
        _raw(
            "UPDATE paragraph_format SET font_family = 'Times-Roman' WHERE id = %s",
            [_db_id(paragraph_format.id)],
        )


@pytest.mark.rf("RF-08")
@pytest.mark.inv("INV-01")
def test_raw_update_image_placement_on_published_version_rejected(
    published_image_placement,
):
    image_placement = published_image_placement["image_placement"]
    with pytest.raises(DatabaseError, match="immutable_after_publish"):
        _raw(
            "UPDATE image_placement SET x_ratio = 0.5 WHERE id = %s",
            [_db_id(image_placement.id)],
        )

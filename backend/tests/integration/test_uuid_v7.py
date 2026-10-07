"""UUIDModel genera UUID v7 — RNF-38, ADR-018.

Test rojo (FASE B): `apps.domain.ids.new_id` aún no existe y el default
del modelo sigue siendo `uuid.uuid4`.
"""
import uuid

import pytest

from apps.domain.ids import new_id
from apps.persistence.models import Person

pytestmark = pytest.mark.django_db


def test_uuid_v7_generated_on_create():
    field = Person._meta.get_field("id")
    assert field.default is new_id

    person = Person.objects.create(dni="70000001", full_name="Test UUID7")

    assert isinstance(person.id, uuid.UUID)
    assert person.id.version == 7
    assert person.id.variant == uuid.RFC_4122

"""Correo de Person al importar (RF-03, causa B de la corrección de envío)."""
import pytest

from apps.persistence.models import Person
from apps.persistence.repositories.person import DjangoPersonRepository


@pytest.mark.django_db
@pytest.mark.rf("RF-03")
def test_upsert_existing_person_with_new_email_updates_and_reports_previous():
    Person.objects.create(dni="12345678", full_name="Ana Pérez", email="ana@viejo.com")

    person, previous = DjangoPersonRepository().upsert_by_dni(
        dni="12345678", full_name="Ana Pérez", email="ana@nuevo.com"
    )

    person.refresh_from_db()
    assert person.email == "ana@nuevo.com"
    assert previous == "ana@viejo.com"


@pytest.mark.django_db
@pytest.mark.rf("RF-03")
def test_upsert_existing_person_with_blank_email_keeps_stored_email():
    Person.objects.create(dni="12345678", full_name="Ana Pérez", email="ana@viejo.com")

    person, previous = DjangoPersonRepository().upsert_by_dni(
        dni="12345678", full_name="Ana Pérez", email=""
    )

    person.refresh_from_db()
    assert person.email == "ana@viejo.com"
    assert previous is None


@pytest.mark.django_db
@pytest.mark.rf("RF-03")
def test_upsert_existing_person_without_email_fills_email():
    Person.objects.create(dni="12345678", full_name="Ana Pérez", email="")

    person, previous = DjangoPersonRepository().upsert_by_dni(
        dni="12345678", full_name="Ana Pérez", email="ana@example.com"
    )

    person.refresh_from_db()
    assert person.email == "ana@example.com"
    assert previous is None or previous == ""

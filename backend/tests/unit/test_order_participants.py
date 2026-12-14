"""Datos estables del participante que compromete la orden (RF-26, RN-26.4, INV-15). Dominio puro."""
from datetime import date

import pytest

from apps.domain.signing.merkle import leaf_hash, merkle_root
from apps.domain.signing.participants import order_leaves, stable_participant_data

pytestmark = [pytest.mark.rf("RF-26"), pytest.mark.inv("INV-15")]

SALT = bytes(range(16))


def _data(**overrides):
    base = {
        "person_enrollment_id": "01a27171-3043-70c8-a10c-ac21aa2763d3",
        "dni": "12345678",
        "full_name": "Ana PRUEBA LOPEZ",
        "email": "ana@example.com",
        "row_data": {"nota": 18, "curso": "Ofimática"},
    }
    base.update(overrides)
    return stable_participant_data(**base)


def test_stable_data_contains_identity_and_row_values_only():
    assert _data() == {
        "person_enrollment_id": "01a27171-3043-70c8-a10c-ac21aa2763d3",
        "dni": "12345678",
        "full_name": "Ana PRUEBA LOPEZ",
        "email": "ana@example.com",
        "row_data": {"curso": "Ofimática", "nota": 18},
    }


def test_stable_data_has_no_issue_date_or_certificate_code():
    keys = set(_data())
    assert not keys & {"issue_date", "certificate_code", "created_at"}


def test_stable_data_converts_dates_and_ids_to_json_primitives():
    data = _data(person_enrollment_id=__import__("uuid").UUID(int=7),
                 row_data={"fecha": date(2026, 12, 13)})
    assert data["person_enrollment_id"] == "00000000-0000-0000-0000-000000000007"
    assert data["row_data"] == {"fecha": "2026-12-13"}


def test_stable_data_treats_missing_row_data_and_email_as_empty():
    data = _data(row_data=None, email=None)
    assert data["row_data"] == {} and data["email"] == ""


@pytest.mark.parametrize("field", ["dni", "full_name"])
def test_stable_data_changes_when_a_committed_value_changes(field):
    assert _data(**{field: "otro"}) != _data()


def test_order_leaves_follow_the_given_order_and_use_the_salt():
    first, second = _data(person_enrollment_id="a"), _data(person_enrollment_id="b")
    leaves = order_leaves(SALT, [first, second])
    assert leaves == [leaf_hash(SALT, first), leaf_hash(SALT, second)]
    assert merkle_root(leaves) != merkle_root(order_leaves(bytes(16), [first, second]))


def test_order_leaves_reject_an_empty_participant_list():
    from apps.domain.exceptions import DomainError

    with pytest.raises(DomainError) as exc:
        order_leaves(SALT, [])
    assert exc.value.code == "no_pending_participants"

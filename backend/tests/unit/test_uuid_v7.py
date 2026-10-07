"""UUID v7 generator — RNF-38, ADR-018.

Tests rojos (FASE B): `apps.domain.ids.new_id` aún no existe.
"""
import time
import uuid

from apps.domain.ids import new_id


def _timestamp_ms(value: uuid.UUID) -> int:
    # RFC 9562: UUID v7 tiene 48 bits de unix_ts_ms en los bits
    # altos. Por eso id.int >> 80 extrae el timestamp.
    return value.int >> 80


def test_uuid_v7_version_and_variant():
    value = new_id()

    assert value.version == 7
    assert value.variant == uuid.RFC_4122


def test_uuid_v7_is_ordered_by_time():
    values = []
    for _ in range(5):
        values.append(new_id())
        time.sleep(0.005)

    for earlier, later in zip(values, values[1:], strict=False):
        assert earlier.int < later.int
        assert _timestamp_ms(earlier) <= _timestamp_ms(later)


def test_uuid_v7_is_unique():
    values = {new_id() for _ in range(10_000)}

    assert len(values) == 10_000

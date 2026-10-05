"""Unit tests for the opaque token generator (INV-07, pure)."""
import pytest

from apps.domain.qr.token import generate_token


@pytest.mark.inv("INV-07")
def test_token_has_minimum_length():
    assert len(generate_token()) >= 43


@pytest.mark.inv("INV-07")
def test_tokens_are_unique():
    tokens = {generate_token() for _ in range(10_000)}
    assert len(tokens) == 10_000


@pytest.mark.inv("INV-07")
def test_token_is_str_not_bytes():
    token = generate_token()
    assert isinstance(token, str)
    assert not isinstance(token, bytes)


@pytest.mark.inv("INV-07")
def test_token_does_not_contain_dni():
    # Probabilistic: 32 random bytes will not contain a DNI in practice.
    dni = "12345678"
    assert all(dni not in generate_token() for _ in range(100))

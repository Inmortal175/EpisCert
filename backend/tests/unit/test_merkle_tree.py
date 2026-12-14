"""Árbol de Merkle de la orden de emisión (RF-26, INV-15, RN-26.4). Pruebas puras, sin Django."""
import hashlib
import math
import time

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from apps.domain.exceptions import DomainError
from apps.domain.signing.merkle import (
    MIN_SALT_BYTES,
    canonical_json,
    inclusion_proof,
    inclusion_proofs,
    leaf_hash,
    merkle_root,
    node_hash,
    verify_inclusion,
)

SALT = bytes(range(32))


def _h(prefix: bytes, *parts: bytes) -> bytes:
    return hashlib.sha256(prefix + b"".join(parts)).digest()


def _leaves(n: int) -> list[bytes]:
    return [leaf_hash(SALT, {"i": i}) for i in range(n)]


# --- canonical_json ----------------------------------------------------------------------


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_canonical_json_is_independent_of_key_order():
    assert canonical_json({"b": 1, "a": 2}) == canonical_json({"a": 2, "b": 1})


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_canonical_json_has_no_whitespace_and_keeps_unicode_as_utf8():
    assert canonical_json({"nombre": "Ñandú", "n": [1, True, None]}) == (
        '{"n":[1,true,null],"nombre":"Ñandú"}'.encode()
    )


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_canonical_json_sorts_nested_objects():
    assert canonical_json({"x": {"b": 1, "a": 2}}) == b'{"x":{"a":2,"b":1}}'


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
@pytest.mark.parametrize("value", [1.5, {"a": {1, 2}}, {"a": b"x"}, {1: "x"}, {"a": float("nan")}])
def test_canonical_json_rejects_values_without_a_unique_representation(value):
    with pytest.raises(DomainError) as exc:
        canonical_json(value)
    assert exc.value.code == "invalid_leaf_data"


# --- leaf_hash y node_hash ---------------------------------------------------------------


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_leaf_hash_matches_documented_construction():
    data = {"dni_hash": "x", "name": "Ana"}
    expected = _h(b"\x00", SALT, canonical_json(data))
    assert leaf_hash(SALT, data) == expected


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_leaf_hash_changes_with_the_salt_and_with_the_data():
    data = {"name": "Ana"}
    other_salt = bytes(reversed(SALT))
    assert leaf_hash(SALT, data) != leaf_hash(other_salt, data)
    assert leaf_hash(SALT, data) != leaf_hash(SALT, {"name": "Ana "})


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_leaf_hash_is_independent_of_key_order():
    assert leaf_hash(SALT, {"a": 1, "b": 2}) == leaf_hash(SALT, {"b": 2, "a": 1})


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_leaf_hash_rejects_short_salt():
    assert MIN_SALT_BYTES == 16
    with pytest.raises(DomainError) as exc:
        leaf_hash(b"x" * 15, {"a": 1})
    assert exc.value.code == "invalid_order_salt"


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_node_hash_is_not_symmetric_and_is_domain_separated_from_leaves():
    a, b = _leaves(2)
    assert node_hash(a, b) == _h(b"\x01", a, b)
    assert node_hash(a, b) != node_hash(b, a)
    # Un nodo interno nunca debe poder pasar por una hoja (segundo preimagen).
    assert node_hash(a, b) != leaf_hash(SALT, {"a": a.hex(), "b": b.hex()})


# --- merkle_root -------------------------------------------------------------------------


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_merkle_root_of_a_single_leaf_is_the_leaf():
    (leaf,) = _leaves(1)
    assert merkle_root([leaf]) == leaf


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_merkle_root_of_two_and_three_leaves_matches_independent_computation():
    a, b, c = _leaves(3)
    assert merkle_root([a, b]) == _h(b"\x01", a, b)
    assert merkle_root([a, b, c]) == _h(b"\x01", _h(b"\x01", a, b), c)


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_merkle_root_of_five_leaves_splits_at_the_largest_power_of_two():
    a, b, c, d, e = _leaves(5)
    left = _h(b"\x01", _h(b"\x01", a, b), _h(b"\x01", c, d))
    assert merkle_root([a, b, c, d, e]) == _h(b"\x01", left, e)


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_merkle_root_depends_on_leaf_order_and_content():
    a, b, c = _leaves(3)
    assert merkle_root([a, b, c]) != merkle_root([b, a, c])
    assert merkle_root([a, b, c]) != merkle_root([a, b])


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_merkle_root_rejects_empty_list_and_malformed_leaves():
    with pytest.raises(DomainError) as exc:
        merkle_root([])
    assert exc.value.code == "empty_merkle_tree"
    with pytest.raises(DomainError) as exc:
        merkle_root([b"short"])
    assert exc.value.code == "invalid_merkle_leaf"


# --- inclusion_proof / verify_inclusion --------------------------------------------------


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
@pytest.mark.parametrize("size", [1, 2, 3, 4, 5, 6, 7, 8, 9, 15, 16, 17, 33])
def test_every_leaf_has_a_valid_inclusion_proof(size):
    leaves = _leaves(size)
    root = merkle_root(leaves)
    for index, leaf in enumerate(leaves):
        proof = inclusion_proof(leaves, index)
        assert len(proof) <= math.ceil(math.log2(size)) if size > 1 else proof == []
        assert verify_inclusion(leaf, index, size, proof, root)


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
@pytest.mark.parametrize("size", [2, 3, 5, 8, 13])
def test_inclusion_proof_fails_for_tampered_leaf_index_size_proof_or_root(size):
    leaves = _leaves(size)
    root = merkle_root(leaves)
    index = size // 2
    proof = inclusion_proof(leaves, index)
    other = leaf_hash(SALT, {"i": "otro"})
    assert not verify_inclusion(other, index, size, proof, root)
    assert not verify_inclusion(leaves[index], (index + 1) % size, size, proof, root)
    # El tamaño no está en la raíz (RFC 9162): lo fija la cantidad de la orden firmada. Un tamaño
    # con otra altura de árbol sí debe fallar.
    assert not verify_inclusion(leaves[index], index, size * 4, proof, root)
    assert not verify_inclusion(leaves[index], index, size, proof[:-1], root)
    assert not verify_inclusion(leaves[index], index, size, [*proof, proof[0]], root)
    flipped = bytes([proof[0][0] ^ 1]) + proof[0][1:]
    assert not verify_inclusion(leaves[index], index, size, [flipped, *proof[1:]], root)
    assert not verify_inclusion(leaves[index], index, size, proof, bytes(32))


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
@pytest.mark.parametrize("index", [-1, 3, 100])
def test_inclusion_proof_rejects_index_out_of_range(index):
    with pytest.raises(DomainError) as exc:
        inclusion_proof(_leaves(3), index)
    assert exc.value.code == "invalid_leaf_index"


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
@pytest.mark.parametrize(
    ("index", "size"), [(-1, 3), (3, 3), (0, 0), (0, -1)], ids=["neg", "past_end", "empty", "neg_size"]
)
def test_verify_inclusion_returns_false_instead_of_raising_on_bad_positions(index, size):
    (leaf,) = _leaves(1)
    assert verify_inclusion(leaf, index, size, [], leaf) is False


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
@settings(max_examples=60, deadline=None)
@given(
    names=st.lists(st.text(min_size=1, max_size=12), min_size=1, max_size=40, unique=True),
    data=st.data(),
)
def test_inclusion_roundtrip_holds_for_arbitrary_participants(names, data):
    leaves = [leaf_hash(SALT, {"name": name}) for name in names]
    root = merkle_root(leaves)
    index = data.draw(st.integers(min_value=0, max_value=len(leaves) - 1))
    proof = inclusion_proof(leaves, index)
    assert verify_inclusion(leaves[index], index, len(leaves), proof, root)


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
@pytest.mark.parametrize("size", [1, 2, 3, 7, 8, 21])
def test_inclusion_proofs_returns_the_same_proofs_as_one_by_one(size):
    leaves = _leaves(size)
    assert inclusion_proofs(leaves) == [inclusion_proof(leaves, i) for i in range(size)]


@pytest.mark.rf("RF-26")
@pytest.mark.rnf("RNF-01")
def test_inclusion_proofs_for_a_large_promotion_are_computed_quickly():
    leaves = _leaves(2000)
    started = time.perf_counter()
    proofs = inclusion_proofs(leaves)
    elapsed = time.perf_counter() - started
    root = merkle_root(leaves)
    assert verify_inclusion(leaves[1234], 1234, 2000, proofs[1234], root)
    assert elapsed < 2.0


@pytest.mark.rf("RF-26")
@pytest.mark.inv("INV-15")
def test_inclusion_proofs_rejects_empty_list():
    with pytest.raises(DomainError) as exc:
        inclusion_proofs([])
    assert exc.value.code == "empty_merkle_tree"

"""Árbol de Merkle de la orden de emisión (RF-26, RN-26.4, INV-15). Dominio puro, sin Django.

Sigue la construcción de RFC 6962/9162: separación de dominio entre hojas (0x00) y nodos
internos (0x01), y árbol no balanceado que parte en la mayor potencia de dos menor que `n`
(sin duplicar la última hoja).
"""
import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any

from apps.domain.exceptions import DomainError

MIN_SALT_BYTES = 16
HASH_BYTES = 32
_LEAF_PREFIX = b"\x00"
_NODE_PREFIX = b"\x01"


def _ensure_canonical(value: Any) -> None:
    if value is None or isinstance(value, bool | int | str):
        return
    if isinstance(value, list | tuple):
        for item in value:
            _ensure_canonical(item)
        return
    if isinstance(value, Mapping):
        for key, item in value.items():
            if not isinstance(key, str):
                raise DomainError("invalid_leaf_data", "Las claves de los datos deben ser texto.")
            _ensure_canonical(item)
        return
    raise DomainError(
        "invalid_leaf_data", "Los datos del participante tienen un valor sin representación única."
    )


def canonical_json(value: Any) -> bytes:
    """JSON determinista: claves ordenadas, sin espacios, UTF-8; sin decimales ni tipos ambiguos."""
    _ensure_canonical(value)
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def leaf_hash(salt: bytes, data: Mapping[str, Any]) -> bytes:
    if not isinstance(salt, bytes) or len(salt) < MIN_SALT_BYTES:
        raise DomainError(
            "invalid_order_salt", f"La sal de la orden debe tener al menos {MIN_SALT_BYTES} bytes."
        )
    return hashlib.sha256(_LEAF_PREFIX + salt + canonical_json(data)).digest()


def node_hash(left: bytes, right: bytes) -> bytes:
    return hashlib.sha256(_NODE_PREFIX + left + right).digest()


def _is_hash(value: Any) -> bool:
    return isinstance(value, bytes) and len(value) == HASH_BYTES


def _validated(leaves: Sequence[bytes]) -> list[bytes]:
    if len(leaves) == 0:
        raise DomainError("empty_merkle_tree", "La orden debe cubrir al menos un participante.")
    if not all(_is_hash(leaf) for leaf in leaves):
        raise DomainError("invalid_merkle_leaf", "Cada hoja debe ser un resumen SHA-256 de 32 bytes.")
    return list(leaves)


def _split(size: int) -> int:
    """Mayor potencia de dos estrictamente menor que `size` (size >= 2)."""
    return 1 << ((size - 1).bit_length() - 1)


def _root(leaves: list[bytes]) -> bytes:
    if len(leaves) == 1:
        return leaves[0]
    k = _split(len(leaves))
    return node_hash(_root(leaves[:k]), _root(leaves[k:]))


def _build(leaves: list[bytes]) -> tuple[bytes, list[list[bytes]]]:
    """Raíz y pruebas de todas las hojas, en O(n log n); cada prueba va de abajo hacia arriba."""
    if len(leaves) == 1:
        return leaves[0], [[]]
    k = _split(len(leaves))
    left_root, left_proofs = _build(leaves[:k])
    right_root, right_proofs = _build(leaves[k:])
    proofs = [[*p, right_root] for p in left_proofs] + [[*p, left_root] for p in right_proofs]
    return node_hash(left_root, right_root), proofs


def merkle_root(leaves: Sequence[bytes]) -> bytes:
    return _root(_validated(leaves))


def inclusion_proofs(leaves: Sequence[bytes]) -> list[list[bytes]]:
    return _build(_validated(leaves))[1]


def inclusion_proof(leaves: Sequence[bytes], index: int) -> list[bytes]:
    checked = _validated(leaves)
    if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < len(checked):
        raise DomainError("invalid_leaf_index", "La posición de la hoja no existe en la orden.")
    return _build(checked)[1][index]


def verify_inclusion(
    leaf: bytes, index: int, size: int, proof: Sequence[bytes], root: bytes
) -> bool:
    """Verifica la prueba de pertenencia (RFC 9162, 2.1.3.2). Devuelve False ante datos mal formados."""
    if not (_is_hash(leaf) and _is_hash(root) and all(_is_hash(p) for p in proof)):
        return False
    if (
        isinstance(index, bool)
        or isinstance(size, bool)
        or not isinstance(index, int)
        or not isinstance(size, int)
        or size < 1
        or not 0 <= index < size
    ):
        return False
    fn, sn, current = index, size - 1, leaf
    for sibling in proof:
        if sn == 0:
            return False
        if fn & 1 or fn == sn:
            current = node_hash(sibling, current)
            if not fn & 1:
                while not fn & 1 and fn != 0:
                    fn >>= 1
                    sn >>= 1
        else:
            current = node_hash(current, sibling)
        fn >>= 1
        sn >>= 1
    return sn == 0 and current == root

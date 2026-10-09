"""Traceability verifier for `make verify` (SDD gate).

Cross-checks:

1. Every `RF`/`RNF`/`INV` declared in `docs/spec/` appears in the
   traceability matrix (`docs/traceability/matrix.md`).
2. Every id referenced by a pytest marker (`@pytest.mark.rf/rnf/inv`) is
   actually declared in the spec.
3. The matrix contains no unknown ids.

Fails (exit 1) on any inconsistency.
"""
import re
import sys
from pathlib import Path

RF_PATTERN = re.compile(r"^###\s+(RF-\d+|RNF-\d+)", re.MULTILINE)
INV_PATTERN = re.compile(r"^##\s+(INV-\d+)", re.MULTILINE)
MATRIX_ROW = re.compile(r"^\|\s*(RF-\d+|RNF-\d+|INV-\d+)\s*\|", re.MULTILINE)
MARKER_PATTERN = re.compile(r"mark\.(rf|rnf|inv)\(\s*[\"']([A-Z]+-\d+)[\"']")


def _find_docs_dir() -> Path:
    candidates = [Path.cwd(), *Path(__file__).resolve().parents]
    for base in candidates:
        if (base / "docs" / "spec" / "03-requirements.md").is_file():
            return base / "docs"
    raise SystemExit("no se encontró docs/spec/03-requirements.md")


def declared_ids(docs_dir: Path) -> set[str]:
    requirements = (docs_dir / "spec" / "03-requirements.md").read_text("utf-8")
    invariants = (docs_dir / "spec" / "01-invariants.md").read_text("utf-8")
    return set(RF_PATTERN.findall(requirements)) | set(INV_PATTERN.findall(invariants))


def matrix_ids(docs_dir: Path) -> set[str]:
    matrix = (docs_dir / "traceability" / "matrix.md").read_text("utf-8")
    return set(MATRIX_ROW.findall(matrix))


def referenced_ids(tests_dir: Path) -> set[str]:
    ids: set[str] = set()
    for path in tests_dir.rglob("*.py"):
        ids.update(m[1] for m in MARKER_PATTERN.findall(path.read_text("utf-8")))
    return ids


def main() -> int:
    docs_dir = _find_docs_dir()
    tests_dir = Path(__file__).resolve().parents[1] / "tests"
    if not tests_dir.is_dir():
        tests_dir = Path.cwd() / "tests"

    declared = declared_ids(docs_dir)
    matrix = matrix_ids(docs_dir)
    referenced = referenced_ids(tests_dir)

    missing_in_matrix = sorted(declared - matrix)
    unknown_in_matrix = sorted(matrix - declared)
    unknown_markers = sorted(referenced - declared)

    for req_id in missing_in_matrix:
        print(f"FALTA en la matriz de trazabilidad: {req_id}")
    for req_id in unknown_in_matrix:
        print(f"id en la matriz sin requisito declarado: {req_id}")
    for req_id in unknown_markers:
        print(f"marker de test sin requisito declarado: {req_id}")

    if missing_in_matrix or unknown_in_matrix or unknown_markers:
        print(
            "\nTrazabilidad incompleta: "
            f"{len(missing_in_matrix)} sin evidencia, "
            f"{len(unknown_in_matrix)} ids desconocidos en matriz, "
            f"{len(unknown_markers)} markers sin requisito."
        )
        return 1

    print(
        f"Trazabilidad OK: {len(declared)} requisitos, "
        f"{len(matrix)} con evidencia, {len(referenced)} markers en tests."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Tests de arquitectura: verifican que las reglas de capas se respeten.

Ejecutan `lint-imports` (import-linter) como parte de la suite, de modo
que una violación de Clean Architecture rompa los tests, no solo el CI.
"""
import subprocess

import pytest


@pytest.mark.architecture
def test_import_linter_passes():
    result = subprocess.run(["lint-imports"], capture_output=True)
    assert result.returncode == 0, result.stdout.decode()

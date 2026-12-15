"""Los casos de uso funcionan sobre el motor de D1 (RNF-47, T-293)."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[2]


@pytest.mark.rnf("RNF-47")
def test_use_cases_run_on_the_d1_engine(tmp_path):
    environment = {**os.environ, "MEDIA_ROOT": str(tmp_path / "media")}

    run = subprocess.run(
        [sys.executable, "-m", "tests.d1_flows", str(tmp_path / "flows.sqlite3")],
        cwd=BACKEND,
        env=environment,
        capture_output=True,
        text=True,
        timeout=300,
    )

    assert run.returncode == 0, run.stdout[-6000:] + run.stderr[-3000:]

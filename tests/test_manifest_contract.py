from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def _run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    p = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(
            "CMD_FAILED\n"
            f"cmd={cmd}\n"
            f"cwd={cwd}\n"
            f"stdout={p.stdout}\n"
            f"stderr={p.stderr}\n"
        )
    return p


def _read_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def test_manifest_contract(tmp_path: Path) -> None:
    repo = Path(__file__).resolve().parents[1]
    out1 = tmp_path / "w1.json"
    out2 = tmp_path / "w2.json"
    dig1 = tmp_path / "w1.digest.json"
    dig2 = tmp_path / "w2.digest.json"

    py = sys.executable

    _run([py, "-m", "experiments.run_demo", "--seed", "0", "--out", str(out1)], repo)
    _run([py, "-m", "experiments.run_demo", "--seed", "0", "--out", str(out2)], repo)

    _run([py, "-m", "tools.validate_witness", "--schema", "schemas/witness_v1.schema.json", "--in", str(out1)], repo)
    _run([py, "-m", "tools.validate_witness", "--schema", "schemas/witness_v1.schema.json", "--in", str(out2)], repo)

    _run([py, "-m", "tools.digest_witness", "--in", str(out1), "--out", str(dig1)], repo)
    _run([py, "-m", "tools.digest_witness", "--in", str(out2), "--out", str(dig2)], repo)

    w1 = _read_json(out1)
    w2 = _read_json(out2)
    d1 = _read_json(dig1)
    d2 = _read_json(dig2)

    assert w1["digests"]["sha256_witness"] == w2["digests"]["sha256_witness"]
    assert d1["sha256_witness"] == d2["sha256_witness"]
    assert d1["sha256_witness"] == w1["digests"]["sha256_witness"]

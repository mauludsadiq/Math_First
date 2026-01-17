# experiments/run_demo.py
# Deterministic demo run:
# - builds a tiny verifiable agent
# - records invariants
# - writes witness JSON
#
# Run:
#   python -m experiments.run_demo --seed 0 --out results/demo_witness.json

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from typing import Any, Dict, List

from math_first.mf_core import InvariantRegistry, MFEngine, VerifiableAgent, write_witness_json


def _die(msg: str, code: int = 2) -> None:
    sys.stderr.write(msg.rstrip() + "\n")
    raise SystemExit(code)


def _detect_git_commit() -> str:
    try:
        out = subprocess.check_output(["git", "rev-parse", "HEAD"], stderr=subprocess.DEVNULL)
        return out.decode("utf-8").strip()
    except Exception:
        return ""


def _detect_git_dirty() -> bool:
    try:
        out = subprocess.check_output(["git", "status", "--porcelain"], stderr=subprocess.DEVNULL)
        return len(out.strip()) != 0
    except Exception:
        return False


def main(argv: List[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="run_demo", add_help=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument(
        "--float_policy",
        default="reject",
        choices=["reject", "string"],
        help="How to treat floats inside witnesses.",
    )
    args = ap.parse_args(argv)

    # Digest-stable demo:
    # Timestamp is part of the witness -> part of the sha256.
    # Fix it here so identical runs (same code + same seed) produce identical digests.
    os.environ.setdefault("MF_TIMESTAMP_UTC", "2000-01-01T00:00:00Z")

    # deterministic inputs
    seed = int(args.seed)

    reg = InvariantRegistry()

    @reg.verify("INV-001", "Agent must stay in nonnegative quadrant.")
    def inv_quadrant(s: Dict[str, Any], a: Dict[str, Any], ns: Dict[str, Any]):
        ok = (ns["pos"][0] >= 0) and (ns["pos"][1] >= 0)
        return ok, {"pos": ns["pos"]}

    engine = MFEngine(
        repo_name="Math_First",
        entrypoint=f"python -m experiments.run_demo --seed {seed}",
        registry=reg,
        float_policy=args.float_policy,
    )

    agent = VerifiableAgent(constraints=[inv_quadrant])

    state0 = {"pos": [0, 0]}
    action = {"step": [1, 2]}
    state1 = agent.act(state0, action)

    # witness config input (must be JSON-safe)
    inputs = {
        "seed": seed,
        "start": state0,
        "action": action,
        "end": state1,
    }

    artifacts = [
        # Canonical artifact identity (do not bind digest to caller-specific out paths)
        {"name": "witness", "path": "results/demo_witness.json", "kind": "json"}
    ]

    witness = engine.finalize(
        seed=seed,
        inputs=inputs,
        artifacts=artifacts,
        tests_passed=1,
        tests_failed=0,
        test_names=["INV-001"],
        git_commit=_detect_git_commit(),
        dirty=_detect_git_dirty(),
    )

    out_path = args.out
    out_dir = os.path.dirname(out_path) or "."
    os.makedirs(out_dir, exist_ok=True)

    write_witness_json(out_path, witness)

    # minimal stdout contract: emit digest
    sys.stdout.write(witness["digests"]["sha256_witness"] + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# setup_mf_repo.py
# Auto-conform scaffold generator for Mathematics-First repos.
# Writes:
#   README.md
#   schemas/witness_v1.schema.json
#   tools/digest_witness.py
#   tools/validate_witness.py
#   mf_core.py
#   experiments/run_demo.py
#   tests/test_manifest_contract.py
#   requirements.txt
#   .vscode/*
#
# Usage:
#   python setup_mf_repo.py --out <dir> --repo_name <NAME>

from __future__ import annotations

import argparse
import os
from pathlib import Path


def _die(msg: str, code: int = 2) -> None:
    raise SystemExit(f"ERR: {msg}")


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def _read_template_here(name: str) -> str:
    # Templates are sourced from the scaffold itself (this directory)
    here = Path(__file__).resolve().parent
    p = here / name
    if not p.exists():
        _die(f"missing template file in scaffold: {p}")
    return p.read_text(encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="setup_mf_repo")
    ap.add_argument("--out", required=True, help="Target repo directory")
    ap.add_argument("--repo_name", required=True, help="Repo name for README / demo")
    args = ap.parse_args(argv)

    out_root = Path(args.out).resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    # Copy scaffold files, then patch repo name in README + demo.
    files = [
        "README.md",
        "requirements.txt",
        ".gitignore",
        "mf_core.py",
        "schemas/witness_v1.schema.json",
        "tools/digest_witness.py",
        "tools/validate_witness.py",
        "experiments/run_demo.py",
        "tests/test_manifest_contract.py",
        ".vscode/settings.json",
        ".vscode/launch.json",
    ]

    for rel in files:
        src_text = _read_template_here(rel)
        _write(out_root / rel, src_text)

    # Patch repo name where applicable
    readme = (out_root / "README.md").read_text(encoding="utf-8")
    (out_root / "README.md").write_text(readme.replace("Math_First", args.repo_name), encoding="utf-8")

    demo = (out_root / "experiments/run_demo.py").read_text(encoding="utf-8")
    (out_root / "experiments/run_demo.py").write_text(demo.replace("Math_First", args.repo_name), encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

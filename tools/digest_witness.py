# tools/digest_witness.py
# Deterministic witness digester: canonical JSON -> sha256.

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from typing import Any, Dict


def _die(msg: str, code: int = 2) -> None:
    sys.stderr.write(msg.rstrip() + "\n")
    raise SystemExit(code)


def _read_json(path: str) -> Any:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        _die(f"ERR: file not found: {path}")
    except json.JSONDecodeError as e:
        _die(f"ERR: invalid JSON: {path}: {e}")
    except Exception as e:
        _die(f"ERR: read failed: {path}: {e}")


def _canonical_json_bytes(obj: Any) -> bytes:
    # Strict canonicalization:
    # - UTF-8
    # - sorted keys
    # - no whitespace
    # - no NaN/Infinity
    try:
        s = json.dumps(
            obj,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        return s.encode("utf-8")
    except (TypeError, ValueError) as e:
        _die(f"ERR: cannot canonicalize JSON: {e}")


def _sha256_hex(data: bytes) -> str:
    h = hashlib.sha256()
    h.update(data)
    return h.hexdigest()


def _atomic_write_json(path: str, obj: Any) -> None:
    parent = os.path.dirname(path) or "."
    os.makedirs(parent, exist_ok=True)

    payload = json.dumps(
        obj,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )

    fd = None
    tmp_path = None
    try:
        fd, tmp_path = tempfile.mkstemp(prefix=".tmp_", dir=parent, text=True)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(payload)
            f.write("\n")
        os.replace(tmp_path, path)
    except Exception as e:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
        _die(f"ERR: write failed: {path}: {e}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="digest_witness", add_help=True)
    ap.add_argument("--in", dest="in_path", required=True, help="Input witness JSON")
    ap.add_argument("--out", dest="out_path", required=True, help="Output digest JSON")
    ap.add_argument(
        "--algo",
        dest="algo",
        default="sha256",
        choices=["sha256"],
        help="Digest algorithm (sha256 only)",
    )
    args = ap.parse_args(argv)

    witness = _read_json(args.in_path)

    # Digest convention:
    # The witness digest is computed over the witness with digests.sha256_witness blank.
    # This avoids self-referential hashing.
    if isinstance(witness, dict):
        d = witness.get("digests")
        if isinstance(d, dict) and "sha256_witness" in d:
            d["sha256_witness"] = ""

    w_bytes = _canonical_json_bytes(witness)
    w_hex = _sha256_hex(w_bytes)

    digest: Dict[str, Any] = {
        "digest_version": "v1",
        "algo": args.algo,
        "sha256_witness": f"sha256:{w_hex}",
        "input_path": args.in_path,
        "canonicalization": {
            "json": "dumps(sort_keys=True,separators=(',',':'),allow_nan=False,utf8)",
        },
    }

    _atomic_write_json(args.out_path, digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

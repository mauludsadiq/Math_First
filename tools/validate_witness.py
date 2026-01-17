# tools/validate_witness.py
# Hard-fail witness validator: JSON Schema + canonicalization sanity.

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

try:
    import jsonschema
except Exception:  # pragma: no cover
    jsonschema = None  # type: ignore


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


def _canonicalize_checkable(obj: Any) -> None:
    # Ensures object is JSON-serializable with strict canonical settings
    # (no NaN/Infinity; deterministic key ordering is handled at dump time).
    try:
        json.dumps(
            obj,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError) as e:
        _die(f"ERR: witness not canonicalizable: {e}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="validate_witness", add_help=True)
    ap.add_argument("--schema", required=True, help="JSON Schema path")
    ap.add_argument("--in", dest="in_path", required=True, help="Witness JSON path")
    args = ap.parse_args(argv)

    if jsonschema is None:
        _die("ERR: missing dependency: jsonschema")

    schema = _read_json(args.schema)
    witness = _read_json(args.in_path)

    _canonicalize_checkable(witness)

    try:
        jsonschema.Draft202012Validator(schema).validate(witness)
    except jsonschema.exceptions.SchemaError as e:
        _die(f"ERR: invalid schema: {args.schema}: {e}")
    except jsonschema.exceptions.ValidationError as e:
        loc = ".".join([str(p) for p in e.absolute_path]) if e.absolute_path else "<root>"
        _die(f"ERR: witness violates schema at {loc}: {e.message}")
    except Exception as e:
        _die(f"ERR: validation failed: {e}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

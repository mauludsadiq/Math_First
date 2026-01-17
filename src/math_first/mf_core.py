# mf_core.py
# Mathematics-First unified core:
# - canonical JSON (CID-stable)
# - invariant registry (hard fail)
# - witness builder (minimal schema-aligned)
#
# Style: strict JSON, deterministic ordering, no fluff, hard exits.

from __future__ import annotations

import hashlib
import json
import os
import platform
import sys
import tempfile
import time
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN
from typing import Any, Callable, Dict, List, Optional


def die(msg: str, code: int = 2) -> None:
    sys.stderr.write(msg.rstrip() + "\n")
    raise SystemExit(code)


def _utc_now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _float_to_canon_str(x: float, quant: str = "1e-12") -> str:
    d = Decimal(str(x)).quantize(Decimal(quant), rounding=ROUND_HALF_EVEN)
    s = format(d, "f")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s


def normalize_for_witness(obj: Any, *, float_policy: str = "string") -> Any:
    if isinstance(obj, dict):
        out: Dict[str, Any] = {}
        for k in sorted(obj.keys()):
            if not isinstance(k, str):
                die(f"ERR: non-string dict key in witness: {type(k).__name__}")
            out[k] = normalize_for_witness(obj[k], float_policy=float_policy)
        return out

    if isinstance(obj, list):
        return [normalize_for_witness(x, float_policy=float_policy) for x in obj]

    if isinstance(obj, float):
        if float_policy == "reject":
            die("ERR: float encountered in witness under float_policy=reject")
        if float_policy == "string":
            return _float_to_canon_str(obj)
        die(f"ERR: unknown float_policy: {float_policy}")

    if obj is None or isinstance(obj, (str, int, bool)):
        return obj

    if isinstance(obj, Decimal):
        return str(obj)

    die(f"ERR: non-JSON type in witness: {type(obj).__name__}")


def canonical_json_bytes(obj: Any) -> bytes:
    try:
        s = json.dumps(
            obj,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError) as e:
        die(f"ERR: cannot canonicalize JSON: {e}")
    return s.encode("utf-8")


def sha256_hex(data: bytes) -> str:
    h = hashlib.sha256()
    h.update(data)
    return h.hexdigest()


def atomic_write_text(path: str, text: str) -> None:
    parent = os.path.dirname(path) or "."
    os.makedirs(parent, exist_ok=True)

    fd: Optional[int] = None
    tmp_path: Optional[str] = None
    try:
        fd, tmp_path = tempfile.mkstemp(prefix=".tmp_", dir=parent, text=True)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.write("\n")
        os.replace(tmp_path, path)
    except Exception as e:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
        die(f"ERR: write failed: {path}: {e}")


def write_witness_json(path: str, witness_obj: Any) -> None:
    b = canonical_json_bytes(witness_obj)
    atomic_write_text(path, b.decode("utf-8"))


@dataclass(frozen=True)
class InvariantRecord:
    id: str
    statement: str
    status: str
    metrics: Dict[str, Any]


class InvariantRegistry:
    def __init__(self) -> None:
        self._records: List[InvariantRecord] = []

    def records(self) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for r in self._records:
            out.append(
                {
                    "id": r.id,
                    "statement": r.statement,
                    "status": r.status,
                    "metrics": r.metrics,
                }
            )
        return out

    def assert_inv(
        self,
        inv_id: str,
        statement: str,
        ok: bool,
        metrics: Optional[Dict[str, Any]] = None,
    ) -> None:
        m = metrics or {}
        status = "PASS" if ok else "FAIL"
        self._records.append(InvariantRecord(inv_id, statement, status, m))
        if not ok:
            die(f"ERR: Mathematics-First violation: {inv_id}")

    def verify(self, inv_id: str, statement: str) -> Callable[..., Callable[..., Any]]:
        def deco(fn: Callable[..., Any]) -> Callable[..., Any]:
            def wrapped(*args: Any, **kwargs: Any) -> Any:
                res = fn(*args, **kwargs)
                if isinstance(res, tuple) and len(res) == 2:
                    ok = bool(res[0])
                    metrics = res[1] if isinstance(res[1], dict) else {"result": str(res[1])}
                else:
                    ok = bool(res)
                    metrics = {}

                self.assert_inv(inv_id, statement, ok, metrics)
                return res

            return wrapped

        return deco


class VerifiableAgent:
    def __init__(self, constraints: List[Callable[[Dict[str, Any], Dict[str, Any], Dict[str, Any]], Any]]) -> None:
        self._constraints = constraints

    def act(self, state: Dict[str, Any], action: Dict[str, Any]) -> Dict[str, Any]:
        if "pos" not in state or "step" not in action:
            die("ERR: bad state/action: expected state.pos and action.step")

        x0, y0 = state["pos"]
        dx, dy = action["step"]

        new_state = {"pos": [x0 + dx, y0 + dy]}

        for c in self._constraints:
            c(state, action, new_state)

        return new_state


class MFEngine:
    def __init__(
        self,
        repo_name: str,
        *,
        entrypoint: str,
        registry: InvariantRegistry,
        float_policy: str = "string",
    ) -> None:
        self.repo_name = repo_name
        self.entrypoint = entrypoint
        self.registry = registry
        self.float_policy = float_policy
        # Determinism note:
        # If timestamp is included in the witness, it becomes part of the digest.
        # Re-runs would then produce different digests. To keep CID stability,
        # the engine supports an external fixed timestamp.
        #
        # Recommended:
        #   export MF_TIMESTAMP_UTC=2000-01-01T00:00:00Z
        # or set it programmatically in demos/tests.
        self.timestamp_utc = os.environ.get("MF_TIMESTAMP_UTC") or _utc_now_iso()

    def finalize(
        self,
        *,
        seed: int,
        inputs: Dict[str, Any],
        artifacts: List[Dict[str, Any]],
        tests_passed: int,
        tests_failed: int,
        test_names: Optional[List[str]] = None,
        git_commit: Optional[str] = None,
        dirty: Optional[bool] = None,
    ) -> Dict[str, Any]:
        witness: Dict[str, Any] = {
            "witness_version": "v1",
            "run": {
                "repo_name": self.repo_name,
                "entrypoint": self.entrypoint,
                "timestamp_utc": self.timestamp_utc,
                "seed": seed,
                "env": {
                    "python": platform.python_version(),
                    "platform": platform.platform(),
                    "git_commit": git_commit or "",
                    "dirty": bool(dirty) if dirty is not None else False,
                },
            },
            "inputs": {"config": inputs},
            "outputs": {"artifacts": artifacts},
            "invariants": self.registry.records(),
            "checks": {
                "tests_passed": int(tests_passed),
                "tests_failed": int(tests_failed),
                "test_names": test_names or [],
            },
            "digests": {"sha256_witness": ""},
        }

        norm = normalize_for_witness(witness, float_policy=self.float_policy)
        raw = canonical_json_bytes(norm)
        digest = sha256_hex(raw)
        norm["digests"]["sha256_witness"] = f"sha256:{digest}"
        return norm

# Math_First (Mathematics-First Scaffold)

## 0) System Identity (Mathematics-First)
This repository is **Mathematics-First**.

A claim is valid only if it produces deterministic, checkable witness artifacts.

This repo provides:
- **Spec**: mathematical definitions + invariants
- **Determinism**: seeded/stable execution
- **Witness**: JSON evidence artifacts
- **Checks**: tests that validate invariants
- **Digest**: sha256 commitments to witnesses

Truth = **validated witness**.

---

## 1) Quickstart

### 1.1 Create environment
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 1.2 Run deterministic demo (writes witness JSON)
```bash
python -m experiments.run_demo --seed 0 --out results/demo_witness.json
```

### 1.3 Validate witness schema
```bash
python -m tools.validate_witness --schema schemas/witness_v1.schema.json --in results/demo_witness.json
```

### 1.4 Produce digest artifact
```bash
python -m tools.digest_witness --in results/demo_witness.json --out results/demo_witness.digest.json
```

### 1.5 Run tests
```bash
python -m pytest -q
```

---

## 2) Mathematics-First Contract

A repo is **green** only if:
1. `experiments/run_demo.py` produces a witness JSON deterministically.
2. witness validates against `schemas/witness_v1.schema.json`.
3. digest file exists and binds to canonical JSON.
4. `pytest` passes.

---

## 3) Directory Layout
```
.
├─ mf_core.py
├─ experiments/
│  └─ run_demo.py
├─ schemas/
│  └─ witness_v1.schema.json
├─ tools/
│  ├─ digest_witness.py
│  └─ validate_witness.py
├─ tests/
│  └─ test_manifest_contract.py
├─ results/               # generated
└─ requirements.txt
```

# Evidence & Verification

## Commands
- `python scripts/compliance_check.py`
- `python scripts/generate_sbom.py`
- `python scripts/verify_attestations.py`
- `python scripts/verify_chain.py`

## Endpoints
- `/api/compliance/status`
- `/api/compliance/ai-inventory`
- `/api/compliance/risk-register`
- `/api/compliance/model-registry`
- `/api/compliance/transparency`
- `/api/compliance/ai-disclosure`
- `/api/compliance/data-processing`
- `/api/compliance/subprocessors`
- `/api/compliance/control-matrix`
- `/api/compliance/sbom`
- `/.well-known/security.txt`

## Evidence files
- `COMPLIANCE.md`, `docs/compliance/*.md`, `compliance/*.json`
- `reports/compliance/compliance_report.md` / `.json`
- `reports/latest/MANIFEST.json`, `reports/CHAIN.json`
- `proofs/ots_snapshot.txt` + `.ots`

## Updating
Edit docs under `docs/compliance/`; update registers under `compliance/`;
`python scripts/generate_sbom.py`; `python scripts/compliance_check.py`;
ship with `python scripts/ship.py`.

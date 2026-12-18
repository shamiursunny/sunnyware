#!/usr/bin/env python3
"""Validate compliance artifacts and controls."""
import json, sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

REQUIRED = [
    "COMPLIANCE.md",
    "docs/compliance/README.md",
    "docs/compliance/AI_GOVERNANCE.md",
    "docs/compliance/PRIVACY_AND_DATA_GOVERNANCE.md",
    "docs/compliance/CYBERSECURITY_CRA_NIS2_DORA.md",
    "docs/compliance/VULNERABILITY_DISCLOSURE.md",
    "docs/compliance/ACCESSIBILITY.md",
    "docs/compliance/US_AND_INTERNATIONAL.md",
    "docs/compliance/CONTROL_MATRIX.md",
    "docs/compliance/EVIDENCE_AND_VERIFICATION.md",
    "docs/compliance/AI_TERMS_ADDENDUM.md",
    "docs/compliance/AI_LITERACY.md",
    "docs/compliance/ROADMAP.md",
    "compliance/ai_system_inventory.json",
    "compliance/ai_risk_register.json",
    "compliance/data_processing_register.json",
    "compliance/subprocessors.json",
    "compliance/model_cards.json",
    "compliance/control_matrix.json",
    "compliance/sbom.cdx.json",
    "compliance/security.txt",
]

def main():
    checks = []
    missing = [f for f in REQUIRED if not (REPO / f).exists()]
    checks.append(("required artifacts present", not missing,
                   f"missing={missing}" if missing else "ok"))

    json_ok = True
    json_errors = []
    for f in REQUIRED:
        if f.endswith(".json"):
            try:
                json.loads((REPO / f).read_text(encoding="utf-8"))
            except Exception as e:
                json_ok = False
                json_errors.append(f"{f}: {type(e).__name__}")
    checks.append(("JSON registers valid", json_ok,
                   "; ".join(json_errors) if json_errors else "ok"))

    try:
        bom = json.loads((REPO / "compliance/sbom.cdx.json").read_text(encoding="utf-8"))
        n = len(bom.get("components", []))
        checks.append(("SBOM has components", n >= 10, f"{n} components"))
    except Exception as e:
        checks.append(("SBOM has components", False, str(e)))

    try:
        chat = (REPO / "static/chat.html").read_text(encoding="utf-8", errors="replace")
        checks.append(("UI AI disclosure present",
                       ("AI system" in chat) and ("AI-generated" in chat or "AI generated" in chat),
                       "chat.html"))
        checks.append(("HTML lang attribute", ('lang="en"' in chat or "lang='en'" in chat),
                       "chat.html"))
    except Exception as e:
        checks.append(("UI AI disclosure present", False, str(e)))
        checks.append(("HTML lang attribute", False, str(e)))

    try:
        main_py = (REPO / "src/sunnyware/main.py").read_text(encoding="utf-8", errors="replace")
        checks.append(("compliance router registered", "compliance_routes" in main_py, "main.py"))
        checks.append(("X-AI-Generated header marker", "X-AI-Generated" in main_py, "main.py"))
    except Exception as e:
        checks.append(("compliance router registered", False, str(e)))
        checks.append(("X-AI-Generated header marker", False, str(e)))

    try:
        sec = (REPO / "compliance/security.txt").read_text(encoding="utf-8")
        checks.append(("security.txt has Contact", "Contact:" in sec, "compliance/security.txt"))
    except Exception as e:
        checks.append(("security.txt has Contact", False, str(e)))

    try:
        inv = json.loads((REPO / "compliance/ai_system_inventory.json").read_text(encoding="utf-8"))
        checks.append(("AI inventory has systems", len(inv.get("systems", [])) >= 1,
                       "ai_system_inventory.json"))
    except Exception as e:
        checks.append(("AI inventory has systems", False, str(e)))

    passed = sum(1 for _, ok, _ in checks if ok)
    total = len(checks)
    fails = [c for c in checks if not c[1]]

    print(f"Compliance checks: {passed}/{total} passed")
    for name, ok, detail in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name} — {detail}")

    report_dir = REPO / "reports" / "compliance"
    report_dir.mkdir(parents=True, exist_ok=True)
    md = "# Compliance Report\n\n" + "\n".join(
        f"- {'PASS' if ok else 'FAIL'}: {name} ({detail})" for name, ok, detail in checks
    ) + f"\n\nScore: {passed}/{total}\n"
    (report_dir / "compliance_report.md").write_text(md, encoding="utf-8")
    (report_dir / "compliance_report.json").write_text(
        json.dumps({"passed": passed, "total": total, "checks": [
            {"name": n, "ok": ok, "detail": d} for n, ok, d in checks
        ]}, indent=2), encoding="utf-8"
    )
    return 0 if not fails else 1

if __name__ == "__main__":
    sys.exit(main())

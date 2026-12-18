#!/usr/bin/env python3
"""Make /api/compliance/* public, add CI test deps, patch README."""
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

def patch_main():
    p = REPO / "src" / "sunnyware" / "main.py"
    src = p.read_text(encoding="utf-8")

    # Add /api/compliance to any whitelist line that has /api/auth/sso
    pattern = re.compile(r'(\b\w+)\.startswith\(["\']/api/auth/sso["\']\)')
    def repl(m):
        var = m.group(1)
        return f'{var}.startswith("/api/auth/sso") or {var}.startswith("/api/compliance")'

    new_src, n = pattern.subn(repl, src)
    if n:
        p.write_text(new_src, encoding="utf-8")
        print(f"main.py: added /api/compliance whitelist to {n} condition(s)")
    else:
        print("main.py: no /api/auth/sso whitelist found — check manually")

def patch_ci_deps():
    # requirements-ci.txt
    req = REPO / "requirements-ci.txt"
    if req.exists():
        lines = req.read_text(encoding="utf-8").splitlines()
        added = []
        for pkg in ("defusedxml", "pytest-asyncio"):
            if not any(line.strip().lower().startswith(pkg.lower()) for line in lines):
                lines.append(pkg)
                added.append(pkg)
        if added:
            req.write_text("\n".join(lines) + "\n", encoding="utf-8")
            print(f"requirements-ci.txt: added {added}")
        else:
            print("requirements-ci.txt: deps already present")

    wf = REPO / ".github" / "workflows" / "test-attestation.yml"
    if wf.exists():
        wsrc = wf.read_text(encoding="utf-8")
        if "defusedxml" in wsrc:
            print("test-attestation.yml: defusedxml already present")
        elif "pytest" in wsrc:
            new = re.sub(
                r'(pip install[^\n]*pytest[^\n]*)',
                r'\1 defusedxml pytest-asyncio',
                wsrc, count=1,
            )
            if new != wsrc:
                wf.write_text(new, encoding="utf-8")
                print("test-attestation.yml: appended defusedxml pytest-asyncio")
            else:
                print("test-attestation.yml: could not match pip install line — check manually")

def patch_readme():
    p = REPO / "README.md"
    content = p.read_text(encoding="utf-8")
    if "### Compliance & AI Governance" in content:
        print("README: compliance section already present")
        return

    section = (
        "### Compliance & AI Governance\n\n"
        "- [COMPLIANCE.md](COMPLIANCE.md) — regulatory applicability matrix "
        "(EU AI Act, GDPR, CRA, NIS2, DORA, PLD, Data Act, EAA, US/international)\n"
        "- [AI Governance](docs/compliance/AI_GOVERNANCE.md) — ISO/IEC 42001 + EU AI Act mapping\n"
        "- [Privacy](docs/compliance/PRIVACY_AND_DATA_GOVERNANCE.md) · "
        "[Cyber/CRA/NIS2/DORA](docs/compliance/CYBERSECURITY_CRA_NIS2_DORA.md) · "
        "[Accessibility](docs/compliance/ACCESSIBILITY.md)\n"
        "- Live status: https://sunnyware.app/api/compliance/status · "
        "AI disclosure: https://sunnyware.app/api/compliance/ai-disclosure\n"
        "- Security: https://sunnyware.app/.well-known/security.txt\n\n"
    )
    marker = "### ⛓️ Verifiable Blockchain Integrity"
    if marker in content:
        content = content.replace(marker, section + marker, 1)
    else:
        content += "\n" + section
    p.write_text(content, encoding="utf-8")
    print("README: compliance section inserted")

def main():
    print("Patching compliance public endpoints + CI deps + README\n")
    patch_main()
    patch_ci_deps()
    patch_readme()

    try:
        import py_compile
        py_compile.compile(str(REPO / "src/sunnyware/main.py"), doraise=True)
        print("main.py syntax OK")
    except Exception as e:
        print("main.py syntax error:", e)
        sys.exit(1)

    subprocess.run(["git", "add", "."], cwd=REPO)
    status = subprocess.run(["git", "status", "--porcelain"],
                            cwd=REPO, capture_output=True, text=True)
    if status.stdout.strip():
        subprocess.run(
            ["git", "commit", "-m",
             "fix(compliance): make /api/compliance public; add CI test deps; README compliance section"],
            cwd=REPO,
        )
        print("committed")
    else:
        print("nothing to commit")

    print("\nDone. Run: python scripts/ship.py")

if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""Add missing `import tempfile` to scripts/generate_test_report.py."""
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TARGET = REPO / "scripts" / "generate_test_report.py"


def main():
    print("Fixing missing import tempfile in generate_test_report.py\n")

    if not TARGET.exists():
        print(f"ERROR: {TARGET} not found")
        return 1

    src = TARGET.read_text(encoding="utf-8")

    if re.search(r'^import\s+tempfile\b', src, re.MULTILINE):
        print("✓ import tempfile already present")
        return 0

    # insert after the last existing top-level import
    lines = src.split("\n")
    insert_at = 0
    for i, line in enumerate(lines):
        if line.startswith("import ") or line.startswith("from "):
            insert_at = i + 1

    lines.insert(insert_at, "import tempfile")
    new_src = "\n".join(lines)

    # syntax check before writing
    try:
        compile(new_src, str(TARGET), "exec")
    except SyntaxError as e:
        print(f"ERROR: syntax error: {e}")
        return 1

    TARGET.write_text(new_src, encoding="utf-8")
    print("✓ import tempfile added")

    import subprocess
    subprocess.run(["git", "add", str(TARGET.relative_to(REPO))], cwd=REPO)
    subprocess.run(
        ["git", "commit", "-m",
         "fix(ci): add missing import tempfile in generate_test_report.py"],
        cwd=REPO,
    )
    subprocess.run(["git", "push", "origin", "main"], cwd=REPO)
    subprocess.run(["git", "push", "hf", "main"], cwd=REPO)
    print("\n✓ pushed — Test Attestation workflow will re-run on push")
    return 0


if __name__ == "__main__":
    sys.exit(main())
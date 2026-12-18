#!/usr/bin/env python3
"""Broaden conftest.py except to catch llama_cpp DLL load failures (WinError 1114)."""
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONFTEST = REPO / "tests" / "conftest.py"


def main():
    print("Fixing tests/conftest.py to catch llama_cpp DLL load failures\n")

    if not CONFTEST.exists():
        print(f"ERROR: {CONFTEST} not found")
        return 1

    src = CONFTEST.read_text(encoding="utf-8")

    # Already patched?
    if "except (ImportError, RuntimeError" in src:
        print("✓ conftest already catches RuntimeError — no change needed")
        return 0

    # Find the llama_cpp import block and broaden the except
    # Pattern 1: except ImportError: (the common one)
    new_src, n = re.subn(
        r'(try:\s*\n\s*import llama_cpp[^\n]*\n)\s*except ImportError:',
        r'\1except (ImportError, RuntimeError, OSError):',
        src,
    )
    if n == 0:
        # Pattern 2: catch all — find any "import llama_cpp" inside a try and replace its except
        lines = src.split("\n")
        changed = False
        for i, line in enumerate(lines):
            if re.search(r'^\s*import llama_cpp\b', line):
                # find the next "except"
                for j in range(i + 1, min(i + 10, len(lines))):
                    if re.match(r'^\s*except\s+ImportError\s*:', lines[j]):
                        indent = lines[j][:len(lines[j]) - len(lines[j].lstrip())]
                        lines[j] = f"{indent}except (ImportError, RuntimeError, OSError):"
                        changed = True
                        break
        if changed:
            new_src = "\n".join(lines)
            n = 1
        else:
            print("✗ Could not find 'try: import llama_cpp ... except ImportError:' block")
            print("  Paste lines 15-40 of tests/conftest.py so I can see the exact structure.")
            return 1
    else:
        pass

    CONFTEST.write_text(new_src, encoding="utf-8")
    print("✓ except broadened to (ImportError, RuntimeError, OSError)")

    # Commit
    subprocess.run(["git", "add", "tests/conftest.py"], cwd=REPO, check=True)
    subprocess.run(
        ["git", "commit", "-m",
         "fix(tests): catch llama_cpp DLL load error (RuntimeError) in conftest mock"],
        cwd=REPO,
    )
    subprocess.run(["git", "push", "origin", "main"], cwd=REPO)
    subprocess.run(["git", "push", "hf", "main"], cwd=REPO)
    print("\n✓ pushed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
#!/usr/bin/env python3
"""Fix _format_direct_answer for web_search: it now expects {"results": [...]}
but web_search actually returns {"result": "<markdown string>"}.

Effect after fix:
  - direct-answer path returns the raw markdown string verbatim
  - LLM no longer re-wraps as 'web_search:\\n- result: ...'
  - truncation at 'from slee' disappears (no more LLM max_tokens)
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ORCH = REPO / "src" / "sunnyware" / "orchestrator.py"

ANCHOR = '    if tool_name == "web_search":'
# We insert a shim right after the anchor line, before the existing body.
SHIM = (
    '    if tool_name == "web_search":\n'
    '        # Current shape from WebSearchTool: {"result": "<markdown string>"}\n'
    '        _ws_str = tool_result.get("result") if isinstance(tool_result, dict) else None\n'
    '        if isinstance(_ws_str, str) and _ws_str.strip():\n'
    '            return _ws_str  # already markdown — emit verbatim\n'
)

MARKER = 'Current shape from WebSearchTool'


def main():
    print("=" * 70)
    print("  Patch _format_direct_answer for web_search")
    print("=" * 70 + "\n")

    src = ORCH.read_text(encoding="utf-8")
    if MARKER in src:
        print("  · already patched")
        return 0

    if ANCHOR not in src:
        print("  ✗ anchor not found: " + ANCHOR)
        return 1

    new_src = src.replace(ANCHOR, SHIM, 1)
    backup = ORCH.with_suffix(".bak")
    shutil.copy2(ORCH, backup)
    ORCH.write_text(new_src, encoding="utf-8")

    try:
        import py_compile
        py_compile.compile(str(ORCH), doraise=True)
        backup.unlink()
        print("  ✓ patched, syntax OK")
    except Exception as e:
        shutil.move(str(backup), str(ORCH))
        print(f"  ✗ syntax error, restored: {e}")
        return 1

    print("\nCommitting...")
    subprocess.run(["git", "add", str(ORCH.relative_to(REPO))], cwd=REPO, check=True)
    subprocess.run(
        ["git", "commit", "-m",
         "fix(web_search): emit markdown result verbatim via direct-answer path"],
        cwd=REPO,
    )

    arch = REPO / "scripts" / "_archive"
    arch.mkdir(parents=True, exist_ok=True)
    shutil.move(__file__, arch / Path(__file__).name)
    subprocess.run(["git", "add", "."], cwd=REPO, check=True)
    subprocess.run(["git", "commit", "-m", "chore: archive fix_web_search_direct_answer.py"], cwd=REPO)

    print("\nrunning ship.py...\n")
    r = subprocess.run([sys.executable, str(REPO / "scripts" / "ship.py")], cwd=REPO)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
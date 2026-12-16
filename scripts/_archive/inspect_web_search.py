#!/usr/bin/env python3
"""
READ-ONLY inspection for the web_search rendering/truncation issue.

No files are modified. Prints evidence for:
  1. web_search tool: return shape (dict vs str) and any truncation slices
  2. orchestrator: how web_search results are emitted as direct answers
  3. chat.html: how the 'web_search:' block is rendered, where '- result:' comes from
  4. auto-recover: whether it wraps web_search
"""
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SRC = REPO / "src" / "sunnyware"
CHAT = REPO / "static" / "chat.html"


def section(title):
    print("\n" + "=" * 70)
    print("  " + title)
    print("=" * 70)


def show_file(path: Path, max_lines=120):
    if not path.exists():
        print(f"  (missing) {path}")
        return
    lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
    for i, line in enumerate(lines[:max_lines], 1):
        print(f"{i:4d} | {line}")
    if len(lines) > max_lines:
        print(f"  … ({len(lines) - max_lines} more lines)")


def grep_with_context(path: Path, pattern, before=4, after=8, limit=6):
    if not path.exists():
        print(f"  (missing) {path}")
        return 0
    lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
    hits = 0
    for i, line in enumerate(lines):
        if re.search(pattern, line):
            hits += 1
            if hits > limit:
                print(f"  … more matches in {path.name} (stopped at {limit})")
                break
            lo = max(0, i - before)
            hi = min(len(lines), i + after)
            print(f"\n  --- {path.name} lines {lo+1}-{hi} (match line {i+1}) ---")
            for j in range(lo, hi):
                mark = ">>" if j == i else "  "
                print(f"  {mark} {j+1:4d} | {lines[j]}")
    return hits


def find_web_search_tool():
    section("1. web_search tool file")
    candidates = list(SRC.glob("tools/*web_search*")) + list(SRC.glob("tools/*search*.py"))
    if not candidates:
        print("  no web_search*.py found under src/sunnyware/tools/")
        return None
    for c in candidates:
        print(f"  found: {c.relative_to(REPO)}")
    target = next((c for c in candidates if c.name == "web_search.py"), candidates[0])
    print(f"\n  showing: {target.relative_to(REPO)}\n")
    show_file(target, max_lines=160)
    return target


def check_return_shape(tool_path: Path):
    section("2. Return shape of web_search")
    if not tool_path:
        print("  (no tool file)")
        return
    src = tool_path.read_text(encoding="utf-8", errors="replace")
    returns = re.findall(r'^\s*return\s+(.+)$', src, re.MULTILINE)
    print(f"  return statements found: {len(returns)}")
    for r in returns:
        print(f"    return {r.strip()[:120]}")
    is_dict = any(r.lstrip().startswith("{") or '"result"' in r or "'result'" in r for r in returns)
    has_slice = bool(re.search(r'\[\s*:\s*\d+\s*\]', src))
    print(f"\n  likely returns dict: {is_dict}")
    print(f"  contains slice like [:N]: {has_slice}")
    if has_slice:
        for m in re.finditer(r'.*\[\s*:\s*\d+\s*\].*', src):
            print(f"    slice line: {m.group(0).strip()[:120]}")


def inspect_orchestrator():
    section("3. Orchestrator: direct-answer emit + web_search dispatch")
    orch = SRC / "orchestrator.py"
    if not orch.exists():
        print("  orchestrator.py missing")
        return
    grep_with_context(orch, r'Emitting direct answer', before=10, after=12, limit=2)
    grep_with_context(orch, r'web_search', before=3, after=6, limit=4)


def inspect_router():
    section("4. Keyword router: web_search matching")
    kr = SRC / "keyword_router.py"
    grep_with_context(kr, r'web_search', before=3, after=5, limit=3)


def inspect_frontend():
    section("5. chat.html: how web_search result block is rendered")
    if not CHAT.exists():
        print("  chat.html missing")
        return
    grep_with_context(CHAT, r'web_search\s*:', before=6, after=10, limit=4)
    grep_with_context(CHAT, r'- result:|"result"|\.result\b', before=4, after=6, limit=5)


def inspect_auto_recover():
    section("6. auto-recover references")
    hits = 0
    for p in SRC.rglob("*.py"):
        txt = p.read_text(encoding="utf-8", errors="replace")
        if "auto-recover" in txt or "auto_recover" in txt:
            print(f"  {p.relative_to(REPO)}")
            hits += 1
    if not hits:
        print("  no auto-recover found in src/")


def main():
    print("Sunnyware web_search inspection (READ-ONLY)\n")

    tool = find_web_search_tool()
    check_return_shape(tool)
    inspect_orchestrator()
    inspect_router()
    inspect_frontend()
    inspect_auto_recover()

    section("SUMMARY / NEXT STEP")
    print("""
  Paste the whole output back.

  What to look for (I'll interpret it):
    - Section 2: does web_search return a dict with "result" key?
    - Section 3: does the direct-answer path pass that dict straight through
      without unwrapping?
    - Section 5: does chat.html render each dict key as a '- key:' bullet
      (which would produce exactly the '- result:' prefix seen in the UI)?
    - Section 2: any [:N] slice truncating the result?
""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
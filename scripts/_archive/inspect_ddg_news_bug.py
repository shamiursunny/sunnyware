#!/usr/bin/env python3
"""READ-ONLY inspection: ddg_news TypeError + LLM routing fallback."""
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SRC = REPO / "src" / "sunnyware"

def section(t):
    print("\n" + "=" * 70)
    print("  " + t)
    print("=" * 70)

def show_file(path, max_lines=200):
    if not path.exists():
        print(f"  (missing) {path}")
        return
    lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
    for i, line in enumerate(lines[:max_lines], 1):
        print(f"{i:4d} | {line}")
    if len(lines) > max_lines:
        print(f"  … ({len(lines) - max_lines} more lines)")

def grep_ctx(path, pattern, before=4, after=10, limit=5):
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
            lo, hi = max(0, i - before), min(len(lines), i + after)
            print(f"\n  --- {path.name} lines {lo+1}-{hi} (match line {i+1}) ---")
            for j in range(lo, hi):
                mark = ">>" if j == i else "  "
                print(f"  {mark} {j+1:4d} | {lines[j]}")
    return hits

def main():
    print("Sunnyware inspection: ddg_news TypeError + LLM routing\n")

    section("1. ddg_news tool")
    show_file(SRC / "tools" / "ddg_news.py", max_lines=200)

    section("2. keyword_router: ddg_news and web_search rules")
    kr = SRC / "keyword_router.py"
    grep_ctx(kr, r'ddg_news', before=3, after=6, limit=4)
    grep_ctx(kr, r'web_search', before=2, after=6, limit=5)

    section("3. orchestrator: LLM fallback routing")
    orch = SRC / "orchestrator.py"
    grep_ctx(orch, r'Falling back to Groq', before=8, after=25, limit=3)
    grep_ctx(orch, r'ddg_news', before=3, after=8, limit=5)

    section("4. orchestrator: tool invocation (.run / invoke / call_tool)")
    grep_ctx(orch, r'\.run\(|invoke\(|call_tool|execute_tool|_run_tool|_call_tool',
             before=4, after=10, limit=8)

    section("5. tool registry invocation (tools/__init__.py)")
    init = SRC / "tools" / "__init__.py"
    grep_ctx(init, r'def run|def invoke|def call|async def', before=2, after=10, limit=8)

    section("SUMMARY / NEXT STEP")
    print("""
  Paste the output back. I'll then write ONE fix script targeting:
    - LLM routing: prefer web_search for generic "search ..." queries
    - Orchestrator tool call: drop kwargs the tool doesn't declare
      (so an extra 'description' can never crash a tool again)
""")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
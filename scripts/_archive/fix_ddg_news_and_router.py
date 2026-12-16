#!/usr/bin/env python3
"""Fix ddg_news TypeError + bare 'search <query>' routing.

Two changes:
  1. orchestrator._call_tool: for Style-B tools (multiple kwargs), filter
     args_dict to only the params the tool declares, so an LLM-hallucinated
     kwarg like 'description' can't cause TypeError. Logs dropped kwargs.
  2. keyword_router.search_keywords: add question-style patterns so
     'search who is X' / 'search about X' / etc. route to web_search
     without falling back to the LLM (which was picking ddg_news).
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ORCH = REPO / "src" / "sunnyware" / "orchestrator.py"
KR = REPO / "src" / "sunnyware" / "keyword_router.py"


# ----------------------------------------------------------------------
# 1. orchestrator: filter kwargs for Style-B tools
# ----------------------------------------------------------------------
ORCH_OLD = '''        # Style B: keyword args
        return await tool.run(**args_dict)'''

ORCH_NEW = '''        # Style B: keyword args — filter out unexpected kwargs so an
        # LLM-hallucinated arg (e.g. 'description') can't cause TypeError.
        _has_var_kw = any(
            p.kind == _inspect.Parameter.VAR_KEYWORD
            for p in sig.parameters.values()
        )
        if not _has_var_kw:
            _allowed = set(params)
            _dropped = [k for k in args_dict.keys() if k not in _allowed]
            if _dropped:
                try:
                    print(f"[_call_tool] {getattr(tool, 'name', '?')}: dropped unexpected kwargs {_dropped}", flush=True)
                except Exception:
                    pass
            args_dict = {k: v for k, v in args_dict.items() if k in _allowed}
        return await tool.run(**args_dict)'''


def patch_orchestrator():
    src = ORCH.read_text(encoding="utf-8")
    if ORCH_NEW in src:
        print("  orchestrator already patched")
        return True
    if ORCH_OLD not in src:
        print("  ERROR: orchestrator Style-B block not found")
        return False

    src2 = src.replace(ORCH_OLD, ORCH_NEW, 1)
    backup = ORCH.with_suffix(".bak")
    shutil.copy2(ORCH, backup)
    ORCH.write_text(src2, encoding="utf-8")

    try:
        import py_compile
        py_compile.compile(str(ORCH), doraise=True)
        backup.unlink()
        print("  ✓ orchestrator patched, syntax OK")
        return True
    except Exception as e:
        shutil.move(str(backup), str(ORCH))
        print(f"  ✗ orchestrator syntax error, restored: {e}")
        return False


# ----------------------------------------------------------------------
# 2. keyword_router: add question-word search patterns
# ----------------------------------------------------------------------
def patch_router():
    src = KR.read_text(encoding="utf-8")

    # Find the search_keywords list that ends with "look up"]
    pattern = re.compile(
        r'(    search_keywords = \[[^\]]*?"look up"\])',
        re.DOTALL,
    )
    match = pattern.search(src)
    if not match:
        print("  ERROR: search_keywords list ending with \"look up\"] not found")
        return False

    old_block = match.group(1)
    if "search who" in old_block:
        print("  router already patched")
        return True

    # Replace the trailing `"look up"]` with `"look up", <new items>]`
    new_block = old_block[:-1] + (
        ',\n'
        '                       "search who", "search what", "search where", "search when",\n'
        '                       "search why", "search how", "search about"]'
    )
    src2 = src.replace(old_block, new_block, 1)

    backup = KR.with_suffix(".bak")
    shutil.copy2(KR, backup)
    KR.write_text(src2, encoding="utf-8")

    try:
        import py_compile
        py_compile.compile(str(KR), doraise=True)
        backup.unlink()
        print("  ✓ router patched, syntax OK")
        return True
    except Exception as e:
        shutil.move(str(backup), str(KR))
        print(f"  ✗ router syntax error, restored: {e}")
        return False


def main():
    print("=" * 70)
    print("  Fix ddg_news TypeError + search-query routing")
    print("=" * 70 + "\n")

    if not patch_orchestrator():
        return 1
    if not patch_router():
        return 1

    print("\nCommitting...")
    subprocess.run(
        ["git", "add",
         str(ORCH.relative_to(REPO)),
         str(KR.relative_to(REPO))],
        cwd=REPO, check=True,
    )
    subprocess.run(
        ["git", "commit", "-m",
         "fix(tools): filter LLM kwargs in _call_tool; add bare search->web_search routing"],
        cwd=REPO,
    )

    # Archive helper scripts
    arch = REPO / "scripts" / "_archive"
    arch.mkdir(parents=True, exist_ok=True)
    for fname in ("inspect_ddg_news_bug.py",):
        p = REPO / "scripts" / fname
        if p.exists():
            shutil.move(str(p), str(arch / fname))
            print(f"  archived: {fname}")

    shutil.move(__file__, arch / Path(__file__).name)
    subprocess.run(["git", "add", "."], cwd=REPO, check=True)
    subprocess.run(["git", "commit", "-m", "chore: archive ddg_news fix scripts"], cwd=REPO)

    print("\nrunning ship.py...\n")
    r = subprocess.run([sys.executable, str(REPO / "scripts" / "ship.py")], cwd=REPO)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
#!/usr/bin/env python3
"""
Remove the JS redirect in chat.html that sends mobile users to mobile.html.

Root cause of the blink loop:
  chat.html: if (isMobile && !bypass && !path.includes('/mobile'))
                 location.replace('/static/mobile.html')
  mobile.html: location.replace('/ui')   (our recent change)
  -> chat.html runs again -> loop.

Fix: comment out the JS redirect block. mobile users now stay on /ui,
which has full mobile CSS + Google auth.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CHAT = REPO / "static" / "chat.html"

OLD_BLOCK = """  if (isMobile && !bypass && !window.location.pathname.includes('/mobile')) {
    window.location.replace('/static/mobile.html');
  }"""

NEW_BLOCK = """  // --- Removed by fix_mobile_loop.py ---
  // Previously redirected mobile users to /static/mobile.html, which
  // now redirects back to /ui (loop). /ui is fully mobile-ready, so
  // we keep mobile users here.
  /* if (isMobile && !bypass && !window.location.pathname.includes('/mobile')) {
    window.location.replace('/static/mobile.html');
  } */"""

MARKER = "Removed by fix_mobile_loop.py"


def patch_chat():
    if not CHAT.exists():
        print("  ✗ static/chat.html missing")
        return False

    src = CHAT.read_text(encoding="utf-8")

    if MARKER in src:
        print("  · JS redirect already commented out")
        return False

    if OLD_BLOCK not in src:
        print("  ⚠ exact block not found — trying regex fallback")
        pattern = re.compile(
            r"[ \t]*if\s*\(\s*isMobile\s*&&\s*!bypass\s*&&\s*!window\.location\.pathname\.includes\('/mobile'\)\s*\)\s*\{\s*\n"
            r"[ \t]*window\.location\.replace\('/static/mobile\.html'\);\s*\n"
            r"[ \t]*\}",
            re.MULTILINE,
        )
        new_src, count = pattern.subn(NEW_BLOCK, src, count=1)
        if count == 0:
            print("  ✗ could not find JS redirect block — check chat.html manually")
            return False
        src = new_src
        print("  ✓ JS redirect commented out (regex match)")
    else:
        src = src.replace(OLD_BLOCK, NEW_BLOCK, 1)
        print("  ✓ JS redirect commented out (exact match)")

    backup = CHAT.with_suffix(".bak")
    shutil.copy2(CHAT, backup)
    CHAT.write_text(src, encoding="utf-8")
    backup.unlink()
    return True


def commit(msg):
    subprocess.run(["git", "add", "."], cwd=REPO, check=True)
    r = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=REPO)
    if r.returncode == 0:
        print(f"  · nothing to commit ({msg})")
        return True
    return subprocess.run(["git", "commit", "-m", msg], cwd=REPO).returncode == 0


def self_archive():
    arch = REPO / "scripts" / "_archive"
    arch.mkdir(parents=True, exist_ok=True)
    src = Path(__file__).resolve()
    dst = arch / src.name
    if dst.exists():
        dst.unlink()
    try:
        shutil.move(str(src), str(dst))
    except Exception as e:
        print(f"  ⚠ could not self-archive: {e}")
        return
    commit("chore: archive fix_mobile_loop.py")


def main():
    print("════════════════════════════════════════════════════════════════")
    print("  Sunnyware: fix mobile redirect loop")
    print("════════════════════════════════════════════════════════════════\n")

    changed = patch_chat()
    if not changed:
        print("\nNothing changed — nothing to ship.")
        return 0

    print("\n▸ Committing…")
    if not commit("fix(mobile): remove JS redirect to mobile.html (stops loop)"):
        print("✗ commit failed")
        return 1

    print("▸ Self-archiving…")
    self_archive()

    print("\n▸ Running ship.py (full pipeline)…\n")
    r = subprocess.run([sys.executable, str(REPO / "scripts" / "ship.py")], cwd=REPO)
    if r.returncode != 0:
        print(f"\n⚠️ ship.py exited with code {r.returncode}")
        print("   If it was a transient network error, re-run: python scripts/ship.py")
        return r.returncode

    print("\n════════════════════════════════════════════════════════════════")
    print("  DONE")
    print("════════════════════════════════════════════════════════════════")
    print("""
Verify on your phone:

  1. https://sunnyware.app/ui
     -> should load WITHOUT blinking
     -> Google sign-in works
     -> layout fills screen, no input zoom, history preserved

  2. https://sunnyware.app/static/mobile.html
     -> still redirects to /ui once (no loop)

  3. https://www.sunnyware.app
     -> 301 -> apex
""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
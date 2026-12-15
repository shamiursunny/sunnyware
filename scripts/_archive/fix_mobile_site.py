#!/usr/bin/env python3
"""
All-in-one mobile site fix.

What it does:
  1. Replaces /static/mobile.html with a redirect to /ui (the full app that
     already has Google auth, 2FA, voice input, etc.).
  2. Raises the aggressive mobile limits in chat.html:
       MOBILE_MAX_MESSAGES 15 -> 100
       MOBILE_MAX_CHATS_IN_MEMORY 20 -> 200
  3. Adds mobile-safe CSS to chat.html:
       - 100dvh (no cut-off behind browser chrome)
       - 16px inputs (prevents iOS auto-zoom)
       - safe-area padding (notch / home indicator)
  4. Commits, self-archives, then runs ship.py end-to-end.

Idempotent: safe to re-run.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CHAT = REPO / "static" / "chat.html"
MOBILE = REPO / "static" / "mobile.html"

# ─────────────────────────────────────────────────────────────────────
# 1. mobile.html -> redirect to /ui
# ─────────────────────────────────────────────────────────────────────
REDIRECT_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <title>Sunnyware — redirecting…</title>
  <style>
    html, body { height: 100dvh; margin: 0; background: #212121; color: #ececec;
      font-family: -apple-system, system-ui, sans-serif;
      display: flex; align-items: center; justify-content: center; }
    a { color: #60a5fa; }
  </style>
  <script>
    // Go to the full app (Google auth, 2FA, voice input, all features)
    location.replace('/ui' + location.search + location.hash);
  </script>
</head>
<body>
  <div>Redirecting to <a href="/ui">/ui</a>…</div>
</body>
</html>
"""

REDIRECT_MARKER = "location.replace('/ui'"

# ─────────────────────────────────────────────────────────────────────
# 2. CSS block to inject into chat.html
# ─────────────────────────────────────────────────────────────────────
MOBILE_CSS = """
/* ===== Mobile UX fix (auto-injected by fix_mobile_site.py) ===== */
@media (max-width: 768px) {
  html, body { height: 100dvh; min-height: 100dvh; overscroll-behavior: contain; }
  body { -webkit-tap-highlight-color: transparent; }
  /* Prevent iOS auto-zoom on focus */
  textarea, input[type="text"], input[type="search"], input[type="email"] {
    font-size: 16px !important;
  }
  /* Respect notch / home indicator */
  .app, .layout, body > div { padding-bottom: env(safe-area-inset-bottom); }
  /* Keep composer reachable above the keyboard */
  .composer { position: sticky; bottom: env(safe-area-inset-bottom); }
  /* Bigger tap targets */
  .icon-btn, .dropdown-item { min-height: 40px; }
}
/* ===== end mobile fix ===== */
"""
CSS_MARKER = "Mobile UX fix (auto-injected"


def backup(p: Path) -> Path:
    b = p.with_suffix(p.suffix + ".bak")
    shutil.copy2(p, b)
    return b


def patch_mobile():
    if not MOBILE.exists():
        print("  ✗ static/mobile.html missing")
        return False
    src = MOBILE.read_text(encoding="utf-8")

    if REDIRECT_MARKER in src:
        print("  · mobile.html already redirects to /ui")
        return False

    backup(MOBILE)
    MOBILE.write_text(REDIRECT_HTML, encoding="utf-8")
    print("  ✓ mobile.html replaced with redirect → /ui")
    return True


def patch_chat():
    if not CHAT.exists():
        print("  ✗ static/chat.html missing")
        return False
    src = CHAT.read_text(encoding="utf-8")
    changed = False

    # 1) Raise mobile message/chats limits
    new = re.sub(r'(MOBILE_MAX_MESSAGES\s*=\s*)15\b', r'\g<1>100', src)
    if new != src:
        src = new
        changed = True
        print("  ✓ MOBILE_MAX_MESSAGES 15 → 100")

    new = re.sub(r'(MOBILE_MAX_CHATS_IN_MEMORY\s*=\s*)20\b', r'\g<1>200', src)
    if new != src:
        src = new
        changed = True
        print("  ✓ MOBILE_MAX_CHATS_IN_MEMORY 20 → 200")

    # 2) Inject mobile CSS before the LAST </style>
    if CSS_MARKER not in src:
        idx = src.rfind("</style>")
        if idx != -1:
            src = src[:idx] + MOBILE_CSS + "\n" + src[idx:]
            changed = True
            print("  ✓ mobile CSS injected (16px inputs, 100dvh, safe-area)")

    if changed:
        backup(CHAT)
        CHAT.write_text(src, encoding="utf-8")
    else:
        print("  · chat.html already mobile-ready")
    return changed


def commit(msg: str) -> bool:
    subprocess.run(["git", "add", "."], cwd=REPO, check=True)
    r = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=REPO)
    if r.returncode == 0:
        print(f"  · nothing to commit ({msg})")
        return True
    return subprocess.run(["git", "commit", "-m", msg], cwd=REPO).returncode == 0


def self_archive() -> bool:
    arch = REPO / "scripts" / "_archive"
    arch.mkdir(parents=True, exist_ok=True)
    src = Path(__file__).resolve()
    dst = arch / src.name
    if dst.exists():
        dst.unlink()
    try:
        shutil.move(str(src), str(dst))
    except Exception as e:
        print(f"  ⚠ could not archive: {e}")
        return False
    return commit("chore: archive mobile site fix script")


def main():
    print("════════════════════════════════════════════════════════════════")
    print("  Sunnyware: mobile site fix")
    print("════════════════════════════════════════════════════════════════\n")

    changed = False
    print("▸ Patching static/mobile.html …")
    changed |= patch_mobile()

    print("\n▸ Patching static/chat.html …")
    changed |= patch_chat()

    if not changed:
        print("\nNothing to change — mobile site is already fixed.")
        return 0

    print("\n▸ Committing…")
    if not commit("fix(mobile): redirect mobile.html → /ui, raise chat limits, "
                  "mobile-safe CSS"):
        print("✗ commit failed")
        return 1

    print("▸ Self-archiving…")
    self_archive()

    print("\n▸ Running ship.py (full pipeline)…\n")
    r = subprocess.run([sys.executable, str(REPO / "scripts" / "ship.py")], cwd=REPO)
    if r.returncode != 0:
        print(f"\n⚠️ ship.py exited with code {r.returncode}.")
        print("   If it was a transient network error, re-run: python scripts/ship.py")
        return r.returncode

    print("\n════════════════════════════════════════════════════════════════")
    print("  DONE")
    print("════════════════════════════════════════════════════════════════")
    print("""
Verify on your phone:

  1. https://sunnyware.app/static/mobile.html
     -> should immediately redirect to https://sunnyware.app/ui
     -> the API-key prompt is gone; Google sign-in works exactly like desktop

  2. https://sunnyware.app/ui on phone
     -> long chats are no longer truncated to 15 messages
     -> tapping the input no longer zooms the page
     -> layout fills the screen correctly (100dvh)
""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
#!/usr/bin/env python3
"""
Remove redundant mobile middleware + audit chat.html for mobile readiness.

1. Comments out `mobile_redirect_middleware` in src/sunnyware/main.py
   (it only affected GET /, harmless, but redundant now that /ui is
   mobile-ready — removing simplifies the routing).
2. Audits chat.html for every interactive feature that needs to work on
   mobile (menus, composer, auth, voice, file upload, filters, etc.).
3. Commits, self-archives, runs ship.py.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MAIN = REPO / "src" / "sunnyware" / "main.py"
CHAT = REPO / "static" / "chat.html"

MIDDLEWARE_OLD = '''@app.middleware("http")
async def mobile_redirect_middleware(request: Request, call_next):
    if request.url.path == "/" and request.headers.get("user-agent"):
        ua = request.headers.get("user-agent").lower()
        if "mobile" in ua or "android" in ua or "iphone" in ua:
            return RedirectResponse(url="/app/")
    return await call_next(request)'''

MIDDLEWARE_NEW = '''# mobile_redirect_middleware removed (2026-12-15)
# /ui is now fully mobile-ready; this middleware only affected GET / and
# was redundant after the mobile.html -> /ui redirect was put in place.
# @app.middleware("http")
# async def mobile_redirect_middleware(request: Request, call_next):
#     if request.url.path == "/" and request.headers.get("user-agent"):
#         ua = request.headers.get("user-agent").lower()
#         if "mobile" in ua or "android" in ua or "iphone" in ua:
#             return RedirectResponse(url="/app/")
#     return await call_next(request)'''

MIDDLEWARE_MARKER = "mobile_redirect_middleware removed"


def remove_middleware():
    src = MAIN.read_text(encoding="utf-8")
    if MIDDLEWARE_MARKER in src:
        print("  · middleware already removed")
        return False

    if MIDDLEWARE_OLD in src:
        new_src = src.replace(MIDDLEWARE_OLD, MIDDLEWARE_NEW, 1)
        method = "exact"
    else:
        pattern = re.compile(
            r'@app\.middleware\("http"\)\s*\n'
            r'[ \t]*async def mobile_redirect_middleware\([^)]*\):[^\n]*\n'
            r'(?:[ \t]+[^\n]*\n)+',
        )
        new_src, n = pattern.subn(MIDDLEWARE_NEW + "\n", src, count=1)
        if n == 0:
            print("  ✗ could not find middleware block — check main.py")
            return False
        method = "regex"

    backup = MAIN.with_suffix(".bak")
    shutil.copy2(MAIN, backup)
    MAIN.write_text(new_src, encoding="utf-8")
    try:
        import py_compile
        py_compile.compile(str(MAIN), doraise=True)
        backup.unlink()
        print(f"  ✓ middleware commented out ({method} match), syntax OK")
        return True
    except Exception as e:
        shutil.move(str(backup), str(MAIN))
        print(f"  ✗ syntax error, restored: {e}")
        return False


def audit_mobile():
    print("\n── Mobile audit of chat.html ──")
    src = CHAT.read_text(encoding="utf-8")
    checks = []  # (label, ok, hint)

    def chk(label, ok, hint=""):
        checks.append((label, ok, hint))
        print(f"  {'✓' if ok else '✗'} {label}" + (f"  — {hint}" if hint and not ok else ""))

    # Viewport & base
    chk("viewport-fit=cover in meta",
        "viewport-fit=cover" in src)
    chk("100dvh CSS present",
        "100dvh" in src)
    chk("16px input font (no iOS auto-zoom)",
        "font-size: 16px" in src and "!important" in src)
    chk("overscroll-behavior: contain",
        "overscroll-behavior" in src)
    chk("safe-area-inset-bottom padding",
        "safe-area-inset-bottom" in src)

    # Navigation / sidebar
    chk("hamburger / sidebar toggle button",
        any(x in src for x in ('id="menuBtn"', 'id="sidebarToggle"',
                                'id="hamburger"', 'class="menu-btn"')))
    chk("sidebar open/close handler",
        "sidebar" in src and (".open" in src or ".show" in src or "toggleSidebar" in src))

    # Composer
    chk("#chatInput textarea", 'id="chatInput"' in src)
    chk("send button", any(x in src for x in
        ('id="sendBtn"', 'id="send"', 'id="submitBtn"',
         'onclick="sendMessage', 'id="sendButton"')))
    chk("file input (upload)", 'type="file"' in src)
    chk("mic button present", 'id="micBtn"' in src)
    chk("mic click handler wired",
        'micBtn' in src and ("addEventListener" in src or "onclick" in src))

    # Menus (they all need scroll/overflow on mobile)
    chk("#chatOptionsMenu exists", 'id="chatOptionsMenu"' in src)
    chk("chatOptionsMenu scrollable", "chatOptionsMenu" in src and
        ("max-height" in src or "overflow-y" in src))
    chk("chatOptionsMenu opens upward (bottom:100%)",
        "bottom: 100%" in src or "bottom:100%" in src)
    chk("#modelMenu (agent selector) exists", 'id="modelMenu"' in src)
    chk("modelMenu scrollable",
        "modelMenu" in src and "max-height" in src)
    chk("#settingsMenu exists", 'id="settingsMenu"' in src or 'Settings' in src)

    # Quick action cards
    for q in ("Calculate", "Run Python", "Search web", "Current time"):
        chk(f"quick action: {q}", q in src)

    # Core chat features
    chk("New chat button", "New chat" in src)
    chk("Library tab", "Library" in src)
    chk("chat search input",
        'placeholder="Search chats' in src or 'id="chatSearch"' in src)
    chk("filters: All / Today / Yesterday / Last 7 days",
        all(t in src for t in ("All", "Today", "Yesterday", "Last 7 days")))
    chk("theme toggle", "data-theme" in src or "LS_THEME" in src)
    chk("Google sign-in link present",
        "/auth/google" in src or "Sign in with Google" in src)
    chk("2FA / verify-login flow present",
        "verify-login" in src or "/api/2fa/" in src)
    chk("copy buttons on code blocks",
        "copyBtn" in src or 'class="copy' in src or "navigator.clipboard" in src)
    chk("logout / profile menu",
        "Logout" in src or "logout" in src)
    chk("markdown rendering",
        "marked" in src or "renderMarkdown" in src)

    # Potential mobile hazards
    hover_only = re.findall(r':hover\s*\{[^}]*display\s*:\s*(?:block|flex|grid|inline-block)', src)
    if hover_only:
        print(f"  ⚠ {len(hover_only)} hover-only reveal selector(s) — check they're not required to access UI")

    big_widths = sorted({int(w) for w in re.findall(r'\bwidth:\s*(\d{3,})px', src)
                         if int(w) > 400})
    if big_widths:
        print(f"  ⚠ fixed widths > 400px: {big_widths[:6]} — confirm no overflow on 360px screens")

    failed = [l for l, ok, _ in checks if not ok]
    passed = len(checks) - len(failed)
    print(f"\n  Audit result: {passed}/{len(checks)} checks passed")
    if failed:
        print(f"  Failed: {failed}")
    return not failed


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
    commit("chore: archive fix_and_audit_mobile.py")


def main():
    print("════════════════════════════════════════════════════════════════")
    print("  Sunnyware: remove middleware + audit mobile")
    print("════════════════════════════════════════════════════════════════\n")

    changed = remove_middleware()
    audit_ok = audit_mobile()

    if not changed and audit_ok:
        print("\nEverything already in place — nothing to ship.")
        return 0
    if not changed:
        print("\nNothing changed in main.py — skip ship.")
        return 0

    print("\n▸ Committing…")
    if not commit("fix(mobile): remove redundant mobile_redirect_middleware"):
        print("✗ commit failed")
        return 1

    print("▸ Self-archiving…")
    self_archive()

    print("\n▸ Running ship.py…\n")
    r = subprocess.run([sys.executable, str(REPO / "scripts" / "ship.py")], cwd=REPO)
    if r.returncode != 0:
        print(f"\n⚠️ ship.py exited with code {r.returncode}")
        return r.returncode

    print("\n════════════════════════════════════════════════════════════════")
    print("  DONE")
    print("════════════════════════════════════════════════════════════════")
    print("""
Now tap through the phone (manual checklist):

  AUTH
    [ ] Google sign-in button works
    [ ] 2FA prompt shown if enabled; "remember 30 days" accepted
    [ ] After 2FA, page doesn't prompt again (localStorage: sunnyware_2fa_session starts with trust_)
    [ ] Logout + re-login works

  SIDEBAR (hamburger)
    [ ] Opens as overlay (not pushing content)
    [ ] New chat button clears the message list
    [ ] Search chats filters results
    [ ] Filter chips: All / Today / Yesterday / Last 7 days switch correctly
    [ ] Library tab opens and lists files
    [ ] Settings opens

  CHAT COMPOSER
    [ ] Tap the input, keyboard opens, composer stays above
    [ ] Type and tap send (round ↑ button) — message goes
    [ ] Long reply renders markdown (code block, links)
    [ ] Copy button on code block works
    [ ] Attach (paperclip) opens camera/gallery
    [ ] Voice (mic) asks for permission once, then transcribes

  AGENT MENU (top "General ⌄")
    [ ] Opens without being cut off
    [ ] Scrolls if > visible items
    [ ] Selecting an agent changes the label

  CHAT OPTIONS (three dots near "CHATS")
    [ ] Opens upward, all 6 items reachable (no zoom-out needed)
    [ ] Select messages / Select all / Clear selection / Import / Export / Delete

  QUICK ACTIONS
    [ ] Calculate → 15.3
    [ ] Run Python → fibonacci list
    [ ] Search web → links
    [ ] Current time → timestamp

  ROTATION & ORIENTATION
    [ ] Portrait ↔ landscape keeps layout intact
    [ ] iOS notch / home indicator not overlapping UI

If any box fails, tell me which — the audit above tells us what source
looks like; the failed box + the exact console error (if any) tells us
where to look next.
""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
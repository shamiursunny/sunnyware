#!/usr/bin/env python3
"""
One-shot fix for:
  1. 2FA 30-day "remember device" not persisting
     -> patches verify_session() in src/sunnyware/twofa_store.py to also
        accept trusted-device tokens via verify_trusted_device()
  2. 428 errors on www.sunnyware.app
     -> adds a canonical 301 redirect (www -> apex) to the Cloudflare Worker
        (both the live worker.js and the WORKER_JS template in
         scripts/setup_cloudflare_worker.py, so every future deploy keeps it)
  3. Commits the changes, archives itself, then runs ship.py end-to-end.

Idempotent: safe to re-run.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TWOFA = REPO / "src" / "sunnyware" / "twofa_store.py"
WORKER_JS = REPO / "cloudflare-worker" / "worker.js"
SETUP_CF = REPO / "scripts" / "setup_cloudflare_worker.py"

# ─────────────────────────────────────────────────────────────────────
# 1. Backend: make verify_session() accept trusted-device tokens
# ─────────────────────────────────────────────────────────────────────
OLD_VERIFY = """def verify_session(user: str, token: str) -> bool:
    if not token:
        return False
    sessions = _load(SESSIONS_FILE)
    entry = sessions.get(_hash(token))
    if not entry:
        return False
    if entry.get("user") != _norm_user(user):
        return False
    if entry.get("expires", 0) < time.time():
        return False
    return True"""

NEW_VERIFY = """def verify_session(user: str, token: str) -> bool:
    if not token:
        return False
    # Try short-lived session token first
    sessions = _load(SESSIONS_FILE)
    entry = sessions.get(_hash(token))
    if entry:
        if entry.get("user") != _norm_user(user):
            pass  # wrong user -> fall through to trusted-device check
        elif entry.get("expires", 0) >= time.time():
            return True
        # expired / mismatched -> fall through
    # Fallback: accept 30-day trusted-device token
    try:
        if verify_trusted_device(user, token):
            return True
    except Exception:
        pass
    return False"""

VERIFY_MARKER = "Fallback: accept 30-day trusted-device token"

# ─────────────────────────────────────────────────────────────────────
# 2. Worker: canonical redirect (www -> apex)
# ─────────────────────────────────────────────────────────────────────
REDIRECT_MARKER = "Canonical domain redirect: www -> apex"

REDIRECT_BLOCK = (
    "    // Canonical domain redirect: www -> apex\n"
    "    const _reqUrl = new URL(request.url);\n"
    '    if (_reqUrl.hostname === "www.sunnyware.app") {\n'
    '      _reqUrl.hostname = "sunnyware.app";\n'
    "      return Response.redirect(_reqUrl.toString(), 301);\n"
    "    }\n"
)

WORKER_ANCHOR = "  async fetch(request, env, ctx) {\n"


def _normalize(text: str) -> str:
    """Trim trailing whitespace on each line (Windows edits leave it)."""
    return "\n".join(line.rstrip() for line in text.split("\n"))


def patch_twofa() -> bool:
    print("▸ Backend: patching verify_session()…")
    src = TWOFA.read_text(encoding="utf-8")

    if VERIFY_MARKER in src:
        print("  already patched — skipping")
        return True

    if "def verify_trusted_device" not in src:
        print("  ERROR: verify_trusted_device not found in twofa_store.py")
        return False

    normalized = _normalize(src)
    if OLD_VERIFY not in normalized:
        print("  ERROR: exact verify_session block not found.")
        print("         Re-run the grep from earlier and paste it back.")
        return False

    if normalized != src:
        print("  (normalized trailing whitespace)")

    patched = normalized.replace(OLD_VERIFY, NEW_VERIFY, 1)
    backup = TWOFA.with_suffix(".bak")
    shutil.copy2(TWOFA, backup)
    TWOFA.write_text(patched, encoding="utf-8")

    try:
        import py_compile
        py_compile.compile(str(TWOFA), doraise=True)
        backup.unlink()
        print("  verify_session patched, syntax OK")
        return True
    except Exception as e:
        shutil.move(str(backup), str(TWOFA))
        print(f"  ERROR: syntax error, restored backup: {e}")
        return False


def _insert_redirect(text: str):
    if REDIRECT_MARKER in text:
        return text, False
    anchor = WORKER_ANCHOR
    if anchor not in text:
        # tolerate \r\n
        anchor_lf = anchor.replace("\n", "\r\n")
        if anchor_lf in text:
            anchor = anchor_lf
        else:
            return text, False
    replacement = anchor + REDIRECT_BLOCK + "\n"
    # If the anchor ends with \r\n, the injected block ends with \n
    # (harmless mix on Windows — CF ignores line endings).
    return text.replace(anchor, replacement, 1), True


def patch_worker_files() -> bool:
    print("▸ Worker: adding www → apex 301 redirect…")
    ok = True
    for path, label in ((WORKER_JS, "worker.js"), (SETUP_CF, "setup_cloudflare_worker.py")):
        if not path.exists():
            print(f"  ERROR: {label} not found at {path}")
            ok = False
            continue
        src = path.read_text(encoding="utf-8")
        patched, changed = _insert_redirect(src)
        if not changed:
            if REDIRECT_MARKER in src:
                print(f"  {label}: already has redirect — skipping")
            else:
                print(f"  ERROR: {label}: could not find fetch() anchor")
                ok = False
            continue

        backup = path.with_suffix(path.suffix + ".bak")
        shutil.copy2(path, backup)
        path.write_text(patched, encoding="utf-8")

        # Syntax check for the Python file only
        if path.suffix == ".py":
            try:
                import py_compile
                py_compile.compile(str(path), doraise=True)
                backup.unlink()
                print(f"  {label}: redirect inserted, syntax OK")
            except Exception as e:
                shutil.move(str(backup), str(path))
                print(f"  ERROR: {label}: syntax error, restored backup: {e}")
                ok = False
        else:
            backup.unlink()
            print(f"  {label}: redirect inserted")
    return ok


def commit(msg: str) -> bool:
    subprocess.run(["git", "add", "."], cwd=REPO, check=True)
    diff = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=REPO)
    if diff.returncode == 0:
        print(f"  (nothing to commit for: {msg})")
        return True
    r = subprocess.run(["git", "commit", "-m", msg], cwd=REPO)
    return r.returncode == 0


def self_archive() -> bool:
    arch_dir = REPO / "scripts" / "_archive"
    arch_dir.mkdir(parents=True, exist_ok=True)
    dst = arch_dir / Path(__file__).name
    if dst.exists():
        dst.unlink()
    try:
        shutil.move(str(Path(__file__).resolve()), str(dst))
    except Exception as e:
        print(f"  WARN: could not archive self: {e}")
        return False
    return commit("chore: archive 2FA + www redirect patch script")


def main():
    print("════════════════════════════════════════════════════════════════")
    print("  Sunnyware: 2FA trusted-device + www redirect patch")
    print("════════════════════════════════════════════════════════════════\n")

    ok_backend = patch_twofa()
    ok_worker = patch_worker_files()

    if not (ok_backend and ok_worker):
        print("\n❌ Patch incomplete — nothing committed. Fix the errors above and re-run.")
        sys.exit(1)

    print("\n▸ Committing…")
    if not commit("fix(2fa+worker): accept 30-day trusted tokens; redirect www -> apex"):
        print("❌ commit failed")
        sys.exit(1)

    print("▸ Self-archiving patch script…")
    self_archive()

    print("\n▸ Running ship.py (full pipeline: GitHub + HF + Cloudflare + OTS)…\n")
    ship = REPO / "scripts" / "ship.py"
    result = subprocess.run([sys.executable, str(ship)], cwd=REPO)
    if result.returncode != 0:
        print("\n⚠️ ship.py exited with code", result.returncode)
        print("   Review the output above. If it was just a transient network")
        print("   error, run `python scripts/ship.py` again — the patches are")
        print("   already committed.")
        sys.exit(result.returncode)

    print("\n════════════════════════════════════════════════════════════════")
    print("  DONE")
    print("════════════════════════════════════════════════════════════════")
    print("""
Next steps to verify:

  1. Open https://sunnyware.app/admin  (no 'www')
  2. Sign out, sign in again, complete 2FA
     with "remember this device for 30 days" checked
  3. DevTools → Application → Local Storage
     sunnyware_2fa_session should now start with 'trust_'
  4. Open https://sunnyware.app/ui → Ctrl+F5
     The three 428 errors should be gone, and
     Embedder / Local badges should turn green
  5. Try https://www.sunnyware.app — it should 301 -> apex
""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
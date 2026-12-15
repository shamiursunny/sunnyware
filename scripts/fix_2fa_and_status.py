import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

TWOFA_FILE = Path("src/sunnyware/twofa_store.py")
CHAT_FILE = Path("static/chat.html")
ADMIN_FILE = Path("static/admin-v2.html")


def patch_backend_twofa():
    print("🔧 Patching twofa_store.verify_session() to accept trusted-device tokens...")
    if not TWOFA_FILE.exists():
        print(f"❌ {TWOFA_FILE} not found")
        return False

    src = TWOFA_FILE.read_text(encoding="utf-8")

    old = '''def verify_session(user: str, token: str) -> bool:
    if not token: return False
    sessions = _load(SESSIONS_FILE)
    entry = sessions.get(_hash(token))
    if not entry: return False
    if entry.get("user") != _norm_user(user): return False
    if entry.get("expires", 0) < time.time(): return False
    return True'''

    new = '''def verify_session(user: str, token: str) -> bool:
    if not token: return False
    sessions = _load(SESSIONS_FILE)
    entry = sessions.get(_hash(token))
    if entry:
        if entry.get("user") == _norm_user(user) and entry.get("expires", 0) >= time.time():
            return True
    # Fallback: accept 30-day trusted device token
    try:
        if verify_trusted_device(user, token):
            return True
    except Exception:
        pass
    return False'''

    if new in src:
        print("✅ Backend already patched")
        return True

    if old not in src:
        print("❌ Exact verify_session block not found — aborting backend patch")
        return False

    backup = TWOFA_FILE.with_suffix(".bak")
    shutil.copy2(TWOFA_FILE, backup)
    TWOFA_FILE.write_text(src.replace(old, new, 1), encoding="utf-8")

    try:
        import py_compile
        py_compile.compile(str(TWOFA_FILE), doraise=True)
        backup.unlink()
        print("✅ Backend verify_session patched and syntax checked")
        return True
    except Exception as e:
        shutil.move(str(backup), str(TWOFA_FILE))
        print(f"❌ Syntax error, restored backup: {e}")
        return False


FETCH_WRAPPER = r'''
<script>
/* --- 2FA + status-header fix injected by fix_2fa_and_status.py --- */
(function () {
  const origFetch = window.fetch;
  window.fetch = async function (input, init) {
    let url = '';
    if (typeof input === 'string') url = input;
    else if (input && input.url) url = input.url;

    init = init || {};
    if (url.includes('/api/')) {
      const headers = new Headers(init.headers || {});
      const sess = localStorage.getItem('sunnyware_2fa_session');
      if (sess && !headers.has('X-2FA-Session')) {
        headers.set('X-2FA-Session', sess);
      }
      init.headers = headers;
    }

    const res = await origFetch(input, init);

    // When 2FA login succeeds, store the 30-day trusted token if returned.
    if (url.includes('/api/2fa/verify-login') && res.ok) {
      try {
        const clone = res.clone();
        const data = await clone.json();
        if (data && data.trusted_token) {
          localStorage.setItem('sunnyware_2fa_session', data.trusted_token);
        } else if (data && data.session_token) {
          localStorage.setItem('sunnyware_2fa_session', data.session_token);
        }
      } catch (e) {}
    }
    return res;
  };
})();
</script>
'''


def inject_into_html(path: Path):
    print(f"🔧 Injecting fetch wrapper into {path} ...")
    if not path.exists():
        print(f"❌ {path} not found — skipping")
        return False

    html = path.read_text(encoding="utf-8")

    if "2FA + status-header fix injected" in html:
        print(f"✅ {path} already patched")
        return True

    # inject before the last </body> if present, else append
    if "</body>" in html.lower():
        idx = html.lower().rfind("</body>")
        html = html[:idx] + FETCH_WRAPPER + "\n" + html[idx:]
    else:
        html += "\n" + FETCH_WRAPPER

    backup = path.with_suffix(path.suffix + ".bak")
    shutil.copy2(path, backup)
    path.write_text(html, encoding="utf-8")
    backup.unlink()
    print(f"✅ {path} patched")
    return True


def main():
    print("🚀 Starting 2FA + admin status-header fix\n")
    ok = True
    ok &= patch_backend_twofa()
    ok &= inject_into_html(CHAT_FILE)
    ok &= inject_into_html(ADMIN_FILE)

    if not ok:
        print("\n❌ One or more patches failed — nothing committed")
        sys.exit(1)

    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", str(TWOFA_FILE), str(CHAT_FILE), str(ADMIN_FILE)])
    subprocess.run([
        "git", "commit", "-m",
        "fix(2fa): accept trusted-device tokens and attach 2FA header to all /api fetches"
    ])

    print("\n🎉 Done.")
    print("👉 Deploy with: python scripts/ship.py")
    print("👉 After deploy, log out and complete 2FA again on the domain you use")
    print("   (checking 'remember this device for 30 days'). The badges should recover.")


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""Add post-deploy custom-domain verification to setup_cloudflare_worker.py.

After this patch, every `ship.py` run will:
  - deploy the Worker as before
  - then hit https://sunnyware.app and https://www.sunnyware.app with a HEAD
    request to confirm the domains actually resolve end-to-end
  - print [OK] or [WARN] for each domain

Catches silent binding failures (like the error-10007 Worker-missing case
that took the site down recently).
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SETUP = REPO / "scripts" / "setup_cloudflare_worker.py"

MARKER = "# VERIFY_DOMAINS_AFTER_DEPLOY"

VERIFY_FUNC = '''def _verify_domains():
    """End-to-end HTTP check after deploy: confirm both custom domains
    respond. Catches silent binding failures (Worker missing, routes stolen
    by another Worker, DNS gone)."""
    import urllib.request as _ur
    import urllib.error as _ue
    import time as _time

    _time.sleep(2)  # brief propagation delay after wrangler deploy
    for _url in (f"https://{PUBLIC_HOST}/", f"https://{PUBLIC_HOST_WWW}/"):
        try:
            _req = _ur.Request(
                _url, method="HEAD",
                headers={"User-Agent": "sunnyware-deploy-verify/1.0"},
            )
            with _ur.urlopen(_req, timeout=10) as _r:
                _code = _r.getcode()
            print(f"  [OK] {_url} -> HTTP {_code}")
        except _ue.HTTPError as _e:
            if _e.code < 500:
                print(f"  [OK] {_url} -> HTTP {_e.code}")
            else:
                print(f"  [WARN] {_url} -> HTTP {_e.code}")
                print("         custom domain attached, but Worker/backend errored")
        except Exception as _e:
            print(f"  [WARN] {_url} -> {type(_e).__name__}: {_e}")
            print("         custom domain may NOT be attached — check")
            print("         Cloudflare dashboard -> Worker -> Triggers")


'''

def main():
    print("=" * 70)
    print("  Harden Cloudflare Worker deploy with post-deploy verification")
    print("=" * 70 + "\n")

    if not SETUP.exists():
        print(f"  ERROR: {SETUP} not found")
        return 1

    src = SETUP.read_text(encoding="utf-8")

    if MARKER in src:
        print("  · already patched")
        return 0

    # 1. Insert _verify_domains() before def main(
    if "def main(" not in src:
        print("  ERROR: 'def main(' not found in setup_cloudflare_worker.py")
        return 1
    src = src.replace("def main(", VERIFY_FUNC + "def main(", 1)

    # 2. Insert the call right before the 'Deployment complete.' print
    deploy_done = 'print("\\nDeployment complete.")'
    if deploy_done not in src:
        alt = 'print("Deployment complete.")'
        if alt in src:
            deploy_done = alt
        else:
            print("  ERROR: 'Deployment complete.' print not found")
            print("  Run: grep -n 'Deployment complete' scripts/setup_cloudflare_worker.py")
            return 1

    lines = src.split("\n")
    for i, line in enumerate(lines):
        if deploy_done in line:
            indent = line[:len(line) - len(line.lstrip())]
            call_lines = [
                f"{indent}# VERIFY_DOMAINS_AFTER_DEPLOY — end-to-end HTTP check",
                f"{indent}try:",
                f"{indent}    _verify_domains()",
                f"{indent}except Exception as _e:",
                f'{indent}    print(f"  [WARN] domain verification skipped: {{_e}}")',
                "",
            ]
            lines = lines[:i] + call_lines + lines[i:]
            break

    src = "\n".join(lines)

    # syntax check + write
    backup = SETUP.with_suffix(".bak")
    shutil.copy2(SETUP, backup)
    SETUP.write_text(src, encoding="utf-8")

    try:
        import py_compile
        py_compile.compile(str(SETUP), doraise=True)
        backup.unlink()
        print("  ✓ patched, syntax OK")
    except Exception as e:
        shutil.move(str(backup), str(SETUP))
        print(f"  ✗ syntax error, restored: {e}")
        return 1

    print("\nCommitting...")
    subprocess.run(["git", "add", str(SETUP.relative_to(REPO))], cwd=REPO, check=True)
    subprocess.run(
        ["git", "commit", "-m",
         "ci(cloudflare): verify custom-domain bindings after wrangler deploy"],
        cwd=REPO,
    )

    arch = REPO / "scripts" / "_archive"
    arch.mkdir(parents=True, exist_ok=True)
    shutil.move(__file__, arch / Path(__file__).name)
    subprocess.run(["git", "add", "."], cwd=REPO, check=True)
    subprocess.run(
        ["git", "commit", "-m", "chore: archive harden_cloudflare_deploy.py"],
        cwd=REPO,
    )

    print("\nRunning ship.py...\n")
    r = subprocess.run([sys.executable, str(REPO / "scripts" / "ship.py")], cwd=REPO)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
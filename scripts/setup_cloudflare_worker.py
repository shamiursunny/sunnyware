import os
import shutil
import subprocess
import sys
from pathlib import Path

WORKER_DIR = Path("cloudflare-worker")
WORKER_NAME = "calm-block-fa91"

TARGET_HOST = "shamiur-sunnyware.hf.space"
PUBLIC_HOST = "sunnyware.app"
PUBLIC_HOST_WWW = "www.sunnyware.app"

WORKER_JS = r'''export default {
  async fetch(request, env, ctx) {
    // Canonical domain redirect: www -> apex
    const _reqUrl = new URL(request.url);
    if (_reqUrl.hostname === "www.sunnyware.app") {
      _reqUrl.hostname = "sunnyware.app";
      return Response.redirect(_reqUrl.toString(), 301);
    }

    const TARGET_HOST = "shamiur-sunnyware.hf.space";
    const PUBLIC_HOST = "sunnyware.app";

    const url = new URL(request.url);
    url.hostname = TARGET_HOST;

    const newRequest = new Request(url.toString(), {
      method: request.method,
      headers: request.headers,
      body: request.body,
      redirect: 'manual'
    });

    newRequest.headers.set("Host", TARGET_HOST);
    newRequest.headers.set("X-Forwarded-Host", PUBLIC_HOST);
    newRequest.headers.set("X-Forwarded-Proto", "https");

    const response = await fetch(newRequest);
    const newResponse = new Response(response.body, response);

    newResponse.headers.delete('Content-Security-Policy');
    newResponse.headers.delete('X-Content-Security-Policy');
    newResponse.headers.delete('X-WebKit-CSP');

    let location = newResponse.headers.get("location");
    if (location) {
        let newLocation = location.replace(`https://${TARGET_HOST}`, `https://${PUBLIC_HOST}`);
        if (newLocation.includes('/app/') || newLocation.endsWith('/app')) {
            newLocation = newLocation.replace('/app/', '/ui').replace('/app', '/ui');
        }
        newResponse.headers.set("location", newLocation);
    }

    const setCookie = newResponse.headers.get("set-cookie");
    if (setCookie) {
      const newCookie = setCookie
        .replace(/Domain=shamiur-sunnyware\.hf\.space/gi, `Domain=.${PUBLIC_HOST}`)
        .replace(/Secure/gi, 'Secure; SameSite=None');
      newResponse.headers.set("set-cookie", newCookie);
    }

    return newResponse;
  }
};'''

WRANGLER_TOML = f'''name = "{WORKER_NAME}"
main = "worker.js"
compatibility_date = "2025-01-01"

routes = [
  {{ pattern = "{PUBLIC_HOST}", custom_domain = true }},
  {{ pattern = "{PUBLIC_HOST_WWW}", custom_domain = true }}
]
'''


def find_executable(name: str):
    """Resolve a command name to a real executable path on Windows (handles .cmd/.bat)."""
    # 1) Direct hit via shutil.which (handles PATHEXT on Windows)
    direct = shutil.which(name)
    if direct:
        return direct

    # 2) Try explicit .cmd / .exe suffix
    for ext in (".cmd", ".exe", ".bat"):
        p = shutil.which(name + ext)
        if p:
            return p

    return None


def run(cmd, cwd=None):
    print("  $ " + " ".join(cmd))
    return subprocess.run(cmd, cwd=cwd)


def _verify_domains():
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


def main():
    print("Setting up persistent Cloudflare Worker deployment...\n")

    WORKER_DIR.mkdir(parents=True, exist_ok=True)
    (WORKER_DIR / "worker.js").write_text(WORKER_JS, encoding="utf-8")
    (WORKER_DIR / "wrangler.toml").write_text(WRANGLER_TOML, encoding="utf-8")
    print(f"Wrote {WORKER_DIR}/worker.js and wrangler.toml")

    # Locate wrangler (prefer global install), fallback to npx
    wrangler = find_executable("wrangler")
    if wrangler:
        wrangler_cmd = [wrangler]
        print(f"Using global wrangler: {wrangler}")
    else:
        npx = find_executable("npx")
        if not npx:
            print("ERROR: Neither wrangler nor npx found. Install Node.js, then:")
            print("   npm install -g wrangler")
            sys.exit(1)
        wrangler_cmd = [npx, "wrangler"]
        print(f"Using npx wrangler: {npx}")

    # 1) Verify login
    print("\nChecking Cloudflare login...")
    whoami = run(wrangler_cmd + ["whoami"], cwd=str(WORKER_DIR))
    if whoami.returncode != 0:
        print("\nNot logged in. Run one of:")
        print("   wrangler login")
        print("   or set CLOUDFLARE_API_TOKEN")
        sys.exit(1)
    print("Logged in.")

    # 2) Deploy (this also re-binds the custom domains)
    print("\nDeploying Worker and re-binding custom domains...")
    deploy = run(wrangler_cmd + ["deploy"], cwd=str(WORKER_DIR))
    if deploy.returncode != 0:
        print("\nDeploy failed — see output above.")
        sys.exit(1)

    # VERIFY_DOMAINS_AFTER_DEPLOY — end-to-end HTTP check
    try:
        _verify_domains()
    except Exception as _e:
        print(f"  [WARN] domain verification skipped: {_e}")

    print("\nDeployment complete.")
    print(f"   Worker : {WORKER_NAME}")
    print(f"   Domains: {PUBLIC_HOST} / {PUBLIC_HOST_WWW}")
    print("\nRe-run this script any time to refresh code + domains:")
    print("   python scripts/setup_cloudflare_worker.py")


if __name__ == "__main__":
    main()
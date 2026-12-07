import os
import re
import sys
import subprocess

README_FILE = "README.md"

WEBSITE_SECTION = """### 🌐 Live Website

**Primary URL:** [https://sunnyware.app](https://sunnyware.app)

Sunnyware is publicly accessible at **`sunnyware.app`** — a custom domain secured with **Cloudflare** (SSL/TLS, DDoS protection) and routed to a **Hugging Face Space** backend via a Cloudflare Worker reverse proxy.

| Endpoint | URL |
|----------|-----|
| **Chat UI** | [https://sunnyware.app/ui](https://sunnyware.app/ui) |
| **Status Dashboard** | [https://sunnyware.app/status](https://sunnyware.app/status) |
| **Admin Panel** | [https://sunnyware.app/admin](https://sunnyware.app/admin) |
| **API Docs** | [https://sunnyware.app/docs](https://sunnyware.app/docs) |
| **Health Check** | [https://sunnyware.app/health/ready](https://sunnyware.app/health/ready) |
| **MCP Endpoint** | [https://sunnyware.app/mcp](https://sunnyware.app/mcp) |

**Infrastructure:**
- **Domain:** `sunnyware.app` (with `www.sunnyware.app` redirect)
- **DNS & Proxy:** Cloudflare (SSL/TLS, caching, DDoS protection)
- **Backend Host:** Hugging Face Spaces (free tier, 24/7 uptime)
- **Deployment:** Automated via `python scripts/ship.py`
- **Blockchain Trust:** Every deploy anchored to Bitcoin via OpenTimestamps
- **Code Quality:** SonarCloud (Grade A, 0 issues)

---
"""

def main():
    print("🚀 Final README fix: remove broken badges + add sunnyware.app section...")

    if not os.path.exists(README_FILE):
        print(f"❌ {README_FILE} not found.")
        sys.exit(1)

    with open(README_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Remove ALL SonarCloud API badges (they don't render on GitHub)
    # Pattern matches: [![anything](https://sonarcloud.io/api/project_badges/...)](...)
    content = re.sub(
        r'\[!\[[^\]]*\]\(https://sonarcloud\.io/api/project_badges/[^\)]+\)\]\([^\)]+\)\n\n?',
        '',
        content
    )
    print("✅ Removed broken SonarCloud API badges.")

    # 2. Ensure GitHub Actions badge is present
    if "actions/workflows/sonarcloud.yml/badge.svg" not in content:
        # Find the "Third-Party Code Verification" heading (various forms)
        for anchor in ["### 🔍 Third-Party Code Verification",
                       "### Third-Party Code Verification",
                       "🔍 Third-Party Code Verification"]:
            if anchor in content:
                content = content.replace(
                    anchor,
                    anchor + "\n\n[![SonarCloud Analysis](https://github.com/shamiursunny/sunnyware/actions/workflows/sonarcloud.yml/badge.svg)](https://github.com/shamiursunny/sunnyware/actions/workflows/sonarcloud.yml)\n"
                )
                print(f"✅ Added GitHub Actions badge after: {anchor}")
                break
        else:
            # Fallback: prepend after frontmatter
            if content.startswith("---"):
                parts = content.split("---", 2)
                if len(parts) >= 3:
                    content = f"---{parts[1]}---\n\n[![SonarCloud Analysis](https://github.com/shamiursunny/sunnyware/actions/workflows/sonarcloud.yml/badge.svg)](https://github.com/shamiursunny/sunnyware/actions/workflows/sonarcloud.yml)\n{parts[2].lstrip()}"
                    print("✅ Added GitHub Actions badge after frontmatter (fallback).")

    # 3. Add website section if not present
    if "### 🌐 Live Website" not in content:
        # Try to insert before "Third-Party Code Verification" heading
        inserted = False
        for anchor in ["### 🔍 Third-Party Code Verification",
                       "### Third-Party Code Verification",
                       "🔍 Third-Party Code Verification"]:
            if anchor in content:
                content = content.replace(anchor, WEBSITE_SECTION + "\n" + anchor, 1)
                print(f"✅ Inserted Website section before: {anchor}")
                inserted = True
                break

        if not inserted:
            # Fallback: insert right after YAML frontmatter (which is at the very top)
            if content.startswith("---"):
                parts = content.split("---", 2)
                if len(parts) >= 3:
                    content = f"---{parts[1]}---\n\n{WEBSITE_SECTION}\n{parts[2].lstrip()}"
                    print("✅ Inserted Website section after frontmatter (fallback).")
                    inserted = True

        if not inserted:
            # Final fallback: append at the end
            content += "\n\n" + WEBSITE_SECTION
            print("✅ Inserted Website section at end of README (final fallback).")

    with open(README_FILE, "w", encoding="utf-8") as f:
        f.write(content)

    # 4. Commit and push
    print("\n💾 Committing...")
    subprocess.run(["git", "add", README_FILE])
    subprocess.run(["git", "commit", "-m", "docs: remove broken badges and add sunnyware.app website section"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("\n🎉 Done!")
    print("👉 Hard refresh: https://github.com/shamiursunny/sunnyware")
    print("👉 To deploy to Hugging Face: python scripts/ship.py")

    # Self-archive
    os.makedirs("scripts/_archive", exist_ok=True)
    try:
        os.rename(__file__, "scripts/_archive/fix_readme_final.py")
        print("🧹 Self-archived.")
    except Exception:
        pass

if __name__ == "__main__":
    main()
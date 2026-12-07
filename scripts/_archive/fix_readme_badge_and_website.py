import os
import sys
import re
import subprocess

README_FILE = "README.md"

def main():
    print("🚀 Fixing README badge and adding sunnyware.app website info...")

    if not os.path.exists(README_FILE):
        print(f"❌ {README_FILE} not found.")
        sys.exit(1)

    with open(README_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Replace the broken SonarCloud badge section with a working GitHub Actions badge
    old_badge_section = """### 🔍 Third-Party Code Verification

[![SonarCloud Quality Gate](https://sonarcloud.io/api/project_badges/measure?project=shamiursunny_sunnyware&metric=alert_status)](https://sonarcloud.io/project/overview?id=shamiursunny_sunnyware)

This project is continuously analyzed by **SonarCloud** for Security, Reliability, and Maintainability. Click the badge above to view the live, independent verification dashboard."""

    new_badge_section = """### 🔍 Third-Party Code Verification

[![SonarCloud Analysis](https://github.com/shamiursunny/sunnyware/actions/workflows/sonarcloud.yml/badge.svg)](https://github.com/shamiursunny/sunnyware/actions/workflows/sonarcloud.yml)

[![Quality Gate Status](https://sonarcloud.io/api/project_badges/measure?project=shamiursunny_sunnyware&metric=alert_status)](https://sonarcloud.io/project/overview?id=shamiursunny_sunnyware)

This project is continuously analyzed by **SonarCloud** for Security, Reliability, and Maintainability:
*   **Live Dashboard:** [https://sonarcloud.io/project/overview?id=shamiursunny_sunnyware](https://sonarcloud.io/project/overview?id=shamiursunny_sunnyware)
*   **CI Pipeline:** [GitHub Actions](https://github.com/shamiursunny/sunnyware/actions/workflows/sonarcloud.yml)"""

    if old_badge_section in content:
        content = content.replace(old_badge_section, new_badge_section)
        print("✅ Replaced broken SonarCloud badge with GitHub Actions badge.")
    elif "SonarCloud Quality Gate" in content:
        # Fallback: simple text replacement
        content = content.replace(
            "SonarCloud Quality Gate",
            "![SonarCloud Analysis](https://github.com/shamiursunny/sunnyware/actions/workflows/sonarcloud.yml/badge.svg)"
        )
        print("✅ Fallback badge replacement applied.")

    # 2. Replace all hf.space URLs with sunnyware.app
    url_count = content.count("shamiur-sunnyware.hf.space")
    if url_count > 0:
        content = content.replace("shamiur-sunnyware.hf.space", "sunnyware.app")
        print(f"✅ Replaced {url_count} hf.space URLs with sunnyware.app.")

    # 3. Add website info section after the "Live:" line
    # Find the "Live:" line and add a website section after the endpoints list
    live_pattern = r"(Live: https://sunnyware\.app[^\n]*\n)"
    website_info = """
### 🌐 Live Website

**Primary URL:** [https://sunnyware.app](https://sunnyware.app)

Sunnyware is publicly accessible at **`sunnyware.app`** — a custom domain secured with **Cloudflare** (SSL/TLS, DDoS protection) and routed to a **Hugging Face Space** backend via a Cloudflare Worker reverse proxy.

| Endpoint | URL |
|----------|-----|
| **Chat UI** | [https://sunnyware.app/ui](https://sunnyware.app/ui) |
| **Status Dashboard** | [https://sunnyware.app/status](https://sunnyware.app/status) |
| **Admin Panel** | [https://sunnyware.app/admin](https://sunnyware.app/admin) |
| **API Docs** | [https://sunnyware.app/docs](https://sunnyware.app/docs) |
| **Health Check** | [https://sunnyware.app/health/ready](https://sunnyware.app/health/ready) |

**Infrastructure:**
*   **Domain:** `sunnyware.app` (with `www.sunnyware.app` redirect)
*   **DNS & Proxy:** Cloudflare (SSL/TLS, caching, DDoS protection)
*   **Backend Host:** Hugging Face Spaces (free tier, 24/7 uptime)
*   **Deployment:** Automated via `python scripts/ship.py`
*   **Blockchain Trust:** Every deploy anchored to Bitcoin via OpenTimestamps
*   **Third-Party Audit:** SonarCloud (0 issues, Grade A)

"""
    
    if "### 🌐 Live Website" not in content:
        if re.search(live_pattern, content):
            content = re.sub(live_pattern, r"\1" + website_info, content, count=1)
            print("✅ Added 'Live Website' section with sunnyware.app info.")
        else:
            # Fallback: insert after the "Live:" line or after frontmatter
            print("⚠️ Could not find exact 'Live:' line, trying alternative insertion...")
            if "Author: Shamiur Rashid Sunny" in content:
                content = content.replace(
                    "Author: Shamiur Rashid Sunny",
                    website_info + "\nAuthor: Shamiur Rashid Sunny"
                )
                print("✅ Inserted website section via Author line.")

    with open(README_FILE, "w", encoding="utf-8") as f:
        f.write(content)

    # 4. Commit and push
    print("\n💾 Committing...")
    subprocess.run(["git", "add", README_FILE])
    subprocess.run(["git", "commit", "-m", "docs: fix broken sonar badge and add sunnyware.app website info"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("\n🎉 Done!")
    print("👉 Refresh https://github.com/shamiursunny/sunnyware to see the changes.")
    print("👉 To deploy the README to Hugging Face, run: python scripts/ship.py")

    # Self-archive
    os.makedirs("scripts/_archive", exist_ok=True)
    try:
        os.rename(__file__, "scripts/_archive/fix_readme_badge_and_website.py")
        print("🧹 Self-archived.")
    except Exception:
        pass

if __name__ == "__main__":
    main()
import os
import sys
import subprocess

# Define the SVG content (a clean, scalable robot icon)
SVG_CONTENT = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
  <rect width="100" height="100" rx="20" fill="#0d1b2a"/>
  <circle cx="50" cy="30" r="8" fill="#4cc9f0"/>
  <rect x="30" y="40" width="40" height="30" rx="10" fill="#e0e1dd"/>
  <circle cx="40" cy="55" r="5" fill="#0d1b2a"/>
  <circle cx="60" cy="55" r="5" fill="#0d1b2a"/>
  <path d="M45 65 Q50 70 55 65" stroke="#0d1b2a" stroke-width="2" fill="none"/>
</svg>'''

SVG_PATH = "static/favicon.svg"
PNG_PATH = "static/favicon.png"

def main():
    print("🚀 Starting Automated Favicon Fix (Switching to SVG)...")

    # 1. Create the SVG file
    with open(SVG_PATH, 'w', encoding='utf-8') as f:
        f.write(SVG_CONTENT)
    print(f"✅ Created {SVG_PATH}")

    # 2. Update HTML files to point to the new SVG
    html_files = [
        "static/chat.html",
        "static/admin-v2.html",
        "static/admin.html",
        "static/index.html",
        "static/mobile.html",
        "static/status.html",
        "static/tools.html"
    ]

    for file_path in html_files:
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Replace .png with .svg in the favicon link
            new_content = content.replace('href="/static/favicon.png"', 'href="/static/favicon.svg"')
            
            if new_content != content:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                print(f"✅ Updated favicon link in {file_path}")

    # 3. Remove the binary PNG file (this is what caused the push rejection)
    if os.path.exists(PNG_PATH):
        os.remove(PNG_PATH)
        print(f"🗑️ Removed {PNG_PATH} (binary files are rejected by HF)")

    # 4. Commit and deploy
    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", "."])
    subprocess.run(["git", "commit", "-m", "fix(favicon): use SVG instead of PNG to bypass HF binary rejection"])

    print("\n🚢 Triggering deployment pipeline (ship.py)...")
    subprocess.run([sys.executable, "scripts/ship.py"])

    print("🎉 Done!")

if __name__ == "__main__":
    main()
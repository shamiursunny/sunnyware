import os
import re
import sys
import shutil
import subprocess

# Target all HTML files in the static folder that might need the favicon
HTML_FILES = [
    "static/chat.html",
    "static/admin-v2.html",
    "static/admin.html",
    "static/index.html",
    "static/mobile.html",
    "static/status.html",
    "static/tools.html"
]

FAVICON_TAG = '<link rel="icon" type="image/png" href="/static/favicon.png">\n'

def main():
    print("🚀 Starting Automated Favicon Injection...")
    modified_files = []

    for file_path in HTML_FILES:
        if not os.path.exists(file_path):
            continue
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Check if ANY favicon link already exists
        if re.search(r'<link\s+[^>]*rel=["\'](?:shortcut\s+)?icon["\'][^>]*>', content, re.IGNORECASE):
            # Replace the existing favicon link with our new one
            new_content = re.sub(
                r'<link\s+[^>]*rel=["\'](?:shortcut\s+)?icon["\'][^>]*>',
                FAVICON_TAG.strip(),
                content,
                flags=re.IGNORECASE
            )
            if new_content != content:
                print(f"✅ Updated existing favicon link in {file_path}")
        else:
            # If no favicon exists, inject it right after the <head> tag
            if re.search(r'<head>', content, re.IGNORECASE):
                new_content = re.sub(
                    r'(<head>)',
                    r'\1\n    ' + FAVICON_TAG,
                    content,
                    count=1,
                    flags=re.IGNORECASE
                )
                print(f"✅ Injected new favicon link in {file_path}")
            else:
                print(f"⚠️ No <head> tag found in {file_path}, skipping.")
                continue
        
        # Save only if changes were made
        if new_content != content:
            shutil.copy2(file_path, file_path + ".bak")
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            modified_files.append(file_path)

    # Clean up backups
    for file_path in modified_files:
        if os.path.exists(file_path + ".bak"):
            os.remove(file_path + ".bak")

    if not modified_files:
        print("\nNo changes made. Favicon might already be set correctly.")
    else:
        print("\n💾 Committing changes...")
        subprocess.run(["git", "add", "."])
        status = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True)
        if status.stdout.strip():
            subprocess.run(["git", "commit", "-m", "feat: add custom favicon to static HTML files"])
            
        print("\n🚢 Triggering deployment pipeline (ship.py)...")
        subprocess.run([sys.executable, "scripts/ship.py"])
        
    print("🎉 Done!")

if __name__ == "__main__":
    main()
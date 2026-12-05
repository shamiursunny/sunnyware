import os
import re
import sys
import subprocess

README_FILE = "README.md"
REQ_FILE = "requirements.txt"
TARGET_VERSION = "6.19.0"

def main():
    print(f"🚀 Fixing Gradio Server import (Target SDK: {TARGET_VERSION})...")

    # 1. Update README.md sdk_version
    if not os.path.exists(README_FILE):
        print(f"❌ {README_FILE} not found.")
        sys.exit(1)

    with open(README_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    if re.search(r'^sdk_version:', content, re.MULTILINE):
        new_content = re.sub(
            r'^sdk_version:.*$',
            f'sdk_version: {TARGET_VERSION}',
            content,
            flags=re.MULTILINE
        )
        print(f"✅ Updated sdk_version to {TARGET_VERSION} in README.md")
    else:
        # If not present, inject after 'sdk: gradio'
        if 'sdk: gradio' in content:
            new_content = content.replace(
                'sdk: gradio',
                f'sdk: gradio\nsdk_version: {TARGET_VERSION}'
            )
            print(f"✅ Injected sdk_version: {TARGET_VERSION} into README.md")
        else:
            print("⚠️ Could not find 'sdk: gradio' in README.md. Please check manually.")
            sys.exit(1)

    with open(README_FILE, "w", encoding="utf-8") as f:
        f.write(new_content)

    # 2. (Optional) Ensure requirements.txt has gradio>=6.19.0
    if os.path.exists(REQ_FILE):
        with open(REQ_FILE, "r", encoding="utf-8") as f:
            req_lines = f.readlines()
        updated_req = False
        for i, line in enumerate(req_lines):
            if line.strip().lower().startswith("gradio"):
                req_lines[i] = f"gradio>={TARGET_VERSION}\n"
                updated_req = True
                break
        if not updated_req:
            req_lines.append(f"gradio>={TARGET_VERSION}\n")
            print(f"✅ Added gradio>={TARGET_VERSION} to requirements.txt")
        else:
            print(f"✅ Updated gradio pin to >={TARGET_VERSION} in requirements.txt")

        with open(REQ_FILE, "w", encoding="utf-8") as f:
            f.writelines(req_lines)
    else:
        print("ℹ️ requirements.txt not found. Skipping Gradio pin update.")

    # 3. Commit and push
    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", README_FILE, REQ_FILE])
    subprocess.run(["git", "commit", "-m", f"fix: upgrade Gradio SDK to {TARGET_VERSION} for Server import"])

    print("\n🚢 Pushing to Hugging Face...")
    subprocess.run(["git", "push", "hf", "main"])

    print("🎉 Done! Hugging Face will now rebuild with Gradio", TARGET_VERSION)

if __name__ == "__main__":
    main()
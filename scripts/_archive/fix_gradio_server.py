import os
import re
import sys
import subprocess

README_FILE = "README.md"
TARGET_VERSION = "6.9.0"

def main():
    print(f"🚀 Starting Gradio Server Fix (Targeting SDK: {TARGET_VERSION})...")

    if not os.path.exists(README_FILE):
        print(f"❌ Error: {README_FILE} not found.")
        sys.exit(1)

    with open(README_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # Update or inject the sdk_version
    if re.search(r'^sdk_version:', content, re.MULTILINE):
        new_content = re.sub(
            r'^sdk_version:.*$',
            f'sdk_version: {TARGET_VERSION}',
            content,
            flags=re.MULTILINE
        )
        print(f"✅ Updated sdk_version to {TARGET_VERSION}")
    else:
        if 'sdk: gradio' in content:
            new_content = content.replace(
                'sdk: gradio',
                f'sdk: gradio\nsdk_version: {TARGET_VERSION}'
            )
            print(f"✅ Added sdk_version: {TARGET_VERSION}")
        else:
            print("⚠️ Could not find 'sdk: gradio' in README. Please check manually.")
            sys.exit(1)

    with open(README_FILE, 'w', encoding='utf-8') as f:
        f.write(new_content)

    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", README_FILE])
    subprocess.run(["git", "commit", "-m", f"fix: upgrade gradio SDK to {TARGET_VERSION} for Server import"])

    print("\n🚢 Pushing to Hugging Face...")
    subprocess.run(["git", "push", "hf", "main"])

    print("🎉 Done! Hugging Face will now rebuild with Gradio", TARGET_VERSION)

if __name__ == "__main__":
    main()
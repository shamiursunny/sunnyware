import os
import sys
import subprocess
import re

REQ_FILE = "requirements.txt"
README_FILE = "README.md"

def fix_requirements():
    print("🔍 Checking requirements.txt for gradio pin...")
    if not os.path.exists(REQ_FILE):
        print("⚠️ requirements.txt not found.")
        return

    with open(REQ_FILE, "r", encoding="utf-8") as f:
        lines = f.readlines()

    new_lines = []
    removed = False
    for line in lines:
        # Remove any line that starts with 'gradio' (including whitespace)
        if re.match(r'^\s*gradio', line, re.IGNORECASE):
            print(f"🗑️ Removing: {line.strip()}")
            removed = True
        else:
            new_lines.append(line)

    if removed:
        with open(REQ_FILE, "w", encoding="utf-8") as f:
            f.writelines(new_lines)
        print("✅ gradio pin removed from requirements.txt")
    else:
        print("ℹ️ No gradio pin found in requirements.txt.")

def fix_readme():
    print("🔍 Updating sdk_version in README.md...")
    if not os.path.exists(README_FILE):
        print("⚠️ README.md not found.")
        return

    with open(README_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # Replace or add sdk_version: 6.0.0
    if re.search(r'^sdk_version:', content, re.MULTILINE):
        new_content = re.sub(r'^sdk_version:.*$', 'sdk_version: 6.0.0', content, flags=re.MULTILINE)
        print("✅ Updated sdk_version to 6.0.0")
    else:
        # If not present, insert after 'sdk: gradio'
        if 'sdk: gradio' in content:
            new_content = content.replace('sdk: gradio', 'sdk: gradio\nsdk_version: 6.0.0')
            print("✅ Added sdk_version: 6.0.0")
        else:
            print("⚠️ Could not find 'sdk: gradio' in README. Please check manually.")
            return

    with open(README_FILE, "w", encoding="utf-8") as f:
        f.write(new_content)

def main():
    print("🚀 Starting Gradio Conflict Fix...")
    fix_requirements()
    fix_readme()

    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", REQ_FILE, README_FILE])
    subprocess.run(["git", "commit", "-m", "fix: resolve gradio version conflict and sync sdk_version"])

    print("\n🚢 Pushing to Hugging Face...")
    subprocess.run(["git", "push", "hf", "main"])

    print("🎉 Done! Hugging Face will now rebuild with the correct Gradio version.")

if __name__ == "__main__":
    main()
import os
import sys
import subprocess

README_FILE = "README.md"

YAML_FRONTMATTER = """---
title: Sunnyware
emoji: 🤖
colorFrom: blue
colorTo: green
sdk: gradio
sdk_version: 4.44.0
app_file: app.py
pinned: false
---
"""

def main():
    print("🚀 Starting Hugging Face Configuration Fix...")

    if not os.path.exists(README_FILE):
        print(f"❌ Error: {README_FILE} not found.")
        sys.exit(1)

    with open(README_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # Check if the frontmatter is already present
    if content.startswith("---"):
        print("✅ README.md already has YAML frontmatter. Skipping injection.")
    else:
        print("📦 Injecting required YAML frontmatter...")
        new_content = YAML_FRONTMATTER + content
        
        with open(README_FILE, 'w', encoding='utf-8') as f:
            f.write(new_content)
        print("✨ Successfully added YAML frontmatter to README.md.")

    # Commit and push the fix
    print("\n💾 Committing fix...")
    subprocess.run(["git", "add", README_FILE])
    subprocess.run(["git", "commit", "-m", "fix(hf): restore required YAML frontmatter in README"])
    
    print("\n🚢 Pushing to Hugging Face...")
    subprocess.run(["git", "push", "hf", "main"])
    
    print("🎉 Done! Hugging Face will now rebuild your Space.")

if __name__ == "__main__":
    main()
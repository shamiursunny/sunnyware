import os
import sys
import subprocess
import re

WORKFLOW_FILE = ".github/workflows/sonarcloud.yml"

def main():
    print("🚀 Fixing SonarCloud CI workflow...")

    if not os.path.exists(WORKFLOW_FILE):
        print(f"❌ Error: {WORKFLOW_FILE} not found.")
        sys.exit(1)

    with open(WORKFLOW_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # Check if we already patched it
    if "Exclude llama_cpp_python" in content:
        print("✅ Workflow is already patched. Skipping.")
        return

    # The new 'Install dependencies' block
    old_block = """      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
          pip install pytest pytest-cov"""

    new_block = """      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          # Exclude llama_cpp_python for CI as it lacks compatible wheels
          sed -i '/llama_cpp_python/d' requirements.txt
          pip install -r requirements.txt
          pip install pytest pytest-cov"""

    if old_block not in content:
        print("❌ Could not find the exact 'Install dependencies' block. Please check the YAML manually.")
        sys.exit(1)

    # Replace and save
    new_content = content.replace(old_block, new_block)
    with open(WORKFLOW_FILE, 'w', encoding='utf-8') as f:
        f.write(new_content)

    print("✅ Successfully patched workflow to skip llama_cpp_python.")

    # Commit and push to trigger a new run
    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", WORKFLOW_FILE])
    subprocess.run(["git", "commit", "-m", "ci: skip llama_cpp_python in SonarCloud workflow to fix dependency conflict"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("🎉 Done! Check the Actions tab in 30 seconds to watch the new run.")

if __name__ == "__main__":
    main()
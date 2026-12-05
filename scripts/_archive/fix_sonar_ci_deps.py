import os
import sys
import subprocess

WORKFLOW_FILE = ".github/workflows/sonarcloud.yml"

def main():
    print("🚀 Fixing SonarCloud CI dependencies...")

    if not os.path.exists(WORKFLOW_FILE):
        print(f"❌ Error: {WORKFLOW_FILE} not found.")
        sys.exit(1)

    with open(WORKFLOW_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # Check if we already patched it
    if "defusedxml" in content:
        print("✅ Workflow already includes defusedxml and pytest-asyncio. Skipping.")
        return

    # Update the pip install line in the workflow
    old_pip_install = "pip install pytest pytest-cov"
    new_pip_install = "pip install pytest pytest-cov pytest-asyncio defusedxml"

    if old_pip_install not in content:
        print(f"❌ Could not find the exact line '{old_pip_install}' in {WORKFLOW_FILE}. Please check the YAML manually.")
        sys.exit(1)

    # Replace and save
    new_content = content.replace(old_pip_install, new_pip_install)
    with open(WORKFLOW_FILE, 'w', encoding='utf-8') as f:
        f.write(new_content)

    print("✅ Successfully added defusedxml and pytest-asyncio to the CI workflow.")

    # Commit and push to trigger a new run
    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", WORKFLOW_FILE])
    subprocess.run(["git", "commit", "-m", "ci: install defusedxml and pytest-asyncio for SonarCloud"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("🎉 Done! Check the Actions tab in 30 seconds to watch the new run.")

if __name__ == "__main__":
    main()
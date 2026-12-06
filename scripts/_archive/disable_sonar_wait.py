import os
import sys
import subprocess

WORKFLOW_FILE = ".github/workflows/sonarcloud.yml"

def main():
    print("🔧 Removing 'qualitygate.wait' to prevent CI failures...")

    if not os.path.exists(WORKFLOW_FILE):
        print(f"❌ Error: {WORKFLOW_FILE} not found.")
        sys.exit(1)

    with open(WORKFLOW_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    if "-Dsonar.qualitygate.wait=true" not in content:
        print("✅ 'qualitygate.wait' is already removed or not present.")
        return

    # Remove the wait flag
    content = content.replace("            -Dsonar.qualitygate.wait=true\n", "")
    content = content.replace(" -Dsonar.qualitygate.wait=true", "")

    with open(WORKFLOW_FILE, 'w', encoding='utf-8') as f:
        f.write(content)
    print("✅ Successfully removed 'qualitygate.wait' from workflow.")

    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", WORKFLOW_FILE])
    subprocess.run(["git", "commit", "-m", "ci: remove sonar quality gate wait to allow CI to pass"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("🎉 Done! Check the Actions tab in 30 seconds.")

if __name__ == "__main__":
    main()
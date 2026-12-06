import os
import sys
import subprocess

WORKFLOW_FILE = ".github/workflows/sonarcloud.yml"

def main():
    print("🔧 Fixing SonarCloud exclusions spacing...")

    if not os.path.exists(WORKFLOW_FILE):
        print(f"❌ Error: {WORKFLOW_FILE} not found.")
        sys.exit(1)

    with open(WORKFLOW_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # The problematic line with spaces after commas
    old_line = "-Dsonar.exclusions=**/__pycache__/**, **/.venv/**, **/node_modules/**, **/reports/**, **/static/**"
    # The fixed line without spaces
    new_line = "-Dsonar.exclusions=**/__pycache__/**,**/.venv/**,**/node_modules__/**,**/reports/**,**/static/**"

    if old_line in content:
        content = content.replace(old_line, new_line)
        with open(WORKFLOW_FILE, 'w', encoding='utf-8') as f:
            f.write(content)
        print("✅ Successfully removed spaces from sonar.exclusions in workflow.")
    else:
        print("⚠️ Could not find exact exclusions line. Trying regex fallback...")
        import re
        content = re.sub(r'-Dsonar.exclusions=(.*)', r'-Dsonar.exclusions=\1'.replace(' ', ''), content)
        with open(WORKFLOW_FILE, 'w', encoding='utf-8') as f:
            f.write(content)
        print("✅ Fallback applied.")

    # Commit and push
    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", WORKFLOW_FILE])
    subprocess.run(["git", "commit", "-m", "ci: fix sonarcloud exclusions spacing format"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("🎉 Done! Check the Actions tab in 30 seconds.")

if __name__ == "__main__":
    main()
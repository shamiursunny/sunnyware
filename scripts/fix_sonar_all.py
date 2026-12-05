import os
import sys
import re
import subprocess

WORKFLOW_FILE = ".github/workflows/sonarcloud.yml"
BASH_FILES = ["safe_deploy.sh", "scripts/monitor_watch.sh", "scripts/smoke_test.sh"]
PY_UTC_FILES = [
    "src/sunnyware/tools/browser_screenshot.py",
    "src/sunnyware/tools/pdf_report.py",
    "src/sunnyware/tools/workspace_snapshot.py"
]

def fix_workflow():
    print("🔧 Fixing SonarCloud workflow arguments...")
    with open(WORKFLOW_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # Check if args are already there
    if "-Dsonar.projectKey" in content:
        print("✅ Workflow already has args.")
        return

    old_step = """      - name: SonarCloud Scan
        uses: SonarSource/sonarqube-scan-action@v5.0.0
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          SONAR_TOKEN: ${{ secrets.SONAR_TOKEN }}"""

    new_step = """      - name: SonarCloud Scan
        uses: SonarSource/sonarqube-scan-action@v5.0.0
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          SONAR_TOKEN: ${{ secrets.SONAR_TOKEN }}
        with:
          args: >
            -Dsonar.projectKey=shamiursunny_sunnyware
            -Dsonar.organization=shamiursunny
            -Dsonar.sources=src,scripts
            -Dsonar.tests=src/sunnyware/tests
            -Dsonar.python.coverage.reportPaths=coverage.xml
            -Dsonar.exclusions=**/__pycache__/**, **/.venv/**, **/node_modules/**, **/reports/**, **/static/**
            -Dsonar.newCode.referenceBranch=main"""

    if old_step in content:
        content = content.replace(old_step, new_step)
        with open(WORKFLOW_FILE, 'w', encoding='utf-8') as f:
            f.write(content)
        print("✅ Successfully injected mandatory properties into workflow.")
    else:
        print("⚠️ Could not find exact SonarCloud Scan step in workflow. Please check manually.")

def fix_bash():
    print("🔧 Fixing Bash conditional tests ([ -> [[)...")
    for file in BASH_FILES:
        if os.path.exists(file):
            with open(file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Regex to find [ ... ] and replace with [[ ... ]]
            new_content = re.sub(r'(?<!\[)\[ (.*?) \](?!\])', r'[[ \1 ]]', content)
            
            if new_content != content:
                with open(file, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                print(f"✅ Updated Bash syntax in {file}")

def fix_python_datetime():
    print("🔧 Fixing Python utcnow() deprecations...")
    for file in PY_UTC_FILES:
        if os.path.exists(file):
            with open(file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Replace datetime.utcnow() with datetime.now(datetime.timezone.utc)
            new_content = content.replace(
                "datetime.datetime.utcnow()", 
                "datetime.datetime.now(datetime.timezone.utc)"
            )
            
            if new_content != content:
                with open(file, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                print(f"✅ Fixed datetime.utcnow() in {file}")

def main():
    print("🚀 Starting SonarCloud Auto-Fix...\n")
    
    fix_workflow()
    fix_bash()
    fix_python_datetime()

    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", "."])
    subprocess.run(["git", "commit", "-m", "fix: resolve sonarcloud CI properties and auto-fixable code smells"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("\n🎉 Done! Check the Actions tab in 30 seconds.")

if __name__ == "__main__":
    main()
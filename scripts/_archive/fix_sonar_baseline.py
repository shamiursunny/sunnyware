import os
import sys
import subprocess

PROPS_FILE = "sonar-project.properties"
WORKFLOW_FILE = ".github/workflows/sonarcloud.yml"

def main():
    print("🚀 Fixing SonarCloud baseline and coverage paths...")

    # 1. Fix sonar-project.properties
    if os.path.exists(PROPS_FILE):
        with open(PROPS_FILE, 'r', encoding='utf-8') as f:
            props = f.read()
        
        # Remove the referenceBranch line
        props = props.replace("sonar.newCode.referenceBranch=main\n", "")
        props = props.replace("sonar.newCode.referenceBranch=main", "")
        
        with open(PROPS_FILE, 'w', encoding='utf-8') as f:
            f.write(props)
        print("✅ Removed 'referenceBranch=main' from sonar-project.properties")

    # 2. Fix the workflow args
    if os.path.exists(WORKFLOW_FILE):
        with open(WORKFLOW_FILE, 'r', encoding='utf-8') as f:
            wf = f.read()
        
        # Remove the referenceBranch arg and add qualitygate.wait=true
        wf = wf.replace("            -Dsonar.newCode.referenceBranch=main\n", "")
        if "-Dsonar.qualitygate.wait=true" not in wf:
            wf = wf.replace(
                "            -Dsonar.exclusions=**/__pycache__/**,**/.venv/**,**/node_modules__/**,**/reports/**,**/static/**",
                "            -Dsonar.exclusions=**/__pycache__/**,**/.venv/**,**/node_modules__/**,**/reports/**,**/static/**\n            -Dsonar.qualitygate.wait=true"
            )
        
        with open(WORKFLOW_FILE, 'w', encoding='utf-8') as f:
            f.write(wf)
        print("✅ Updated workflow args (removed referenceBranch, added qualitygate.wait)")

    # 3. Commit and push
    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", PROPS_FILE, WORKFLOW_FILE])
    subprocess.run(["git", "commit", "-m", "ci: fix sonarcloud baseline and force quality gate computation"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("🎉 Done! Check the Actions tab in 30 seconds.")

if __name__ == "__main__":
    main()
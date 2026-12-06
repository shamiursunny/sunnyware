import os
import sys
import subprocess

PROPS_FILE = "sonar-project.properties"
WORKFLOW_FILE = ".github/workflows/sonarcloud.yml"

def main():
    print("🚀 Fixing SonarCloud test path and baseline...")

    # 1. Fix sonar-project.properties
    if os.path.exists(PROPS_FILE):
        with open(PROPS_FILE, 'r', encoding='utf-8') as f:
            props = f.read()
        
        # Fix the tests path
        props = props.replace("sonar.tests=src/sunnyware/tests", "sonar.tests=tests")
        # Remove referenceBranch if present
        props = props.replace("sonar.newCode.referenceBranch=main\n", "")
        props = props.replace("sonar.newCode.referenceBranch=main", "")
        
        with open(PROPS_FILE, 'w', encoding='utf-8') as f:
            f.write(props)
        print("✅ Fixed sonar-project.properties (set tests=tests, removed referenceBranch)")

    # 2. Fix the workflow args
    if os.path.exists(WORKFLOW_FILE):
        with open(WORKFLOW_FILE, 'r', encoding='utf-8') as f:
            wf = f.read()
        
        # Fix the tests path in the args
        wf = wf.replace("-Dsonar.tests=src/sunnyware/tests", "-Dsonar.tests=tests")
        # Remove the referenceBranch arg
        wf = wf.replace("            -Dsonar.newCode.referenceBranch=main\n", "")
        # Fallback if it's on the same line
        wf = wf.replace(" -Dsonar.newCode.referenceBranch=main", "")
        
        with open(WORKFLOW_FILE, 'w', encoding='utf-8') as f:
            f.write(wf)
        print("✅ Fixed workflow args (set tests=tests, removed referenceBranch)")

    # 3. Commit and push
    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", PROPS_FILE, WORKFLOW_FILE])
    subprocess.run(["git", "commit", "-m", "ci: fix sonarcloud test path and remove reference branch"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("🎉 Done! Check the Actions tab in 30 seconds.")

if __name__ == "__main__":
    main()
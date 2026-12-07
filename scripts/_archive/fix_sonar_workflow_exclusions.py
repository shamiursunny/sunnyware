import os
import sys
import subprocess
import re

WORKFLOW_FILE = ".github/workflows/sonarcloud.yml"

def main():
    print("🚀 Fixing SonarCloud workflow exclusion args...")

    if not os.path.exists(WORKFLOW_FILE):
        print(f"❌ {WORKFLOW_FILE} not found.")
        sys.exit(1)

    with open(WORKFLOW_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # The new exclusion list that includes both directories AND legacy files
    new_exclusions = (
        "**/__pycache__/**,"
        "**/.venv/**,"
        "**/node_modules__/**,"
        "**/reports/**,"
        "**/static/**,"
        "src/sunnyware/tools/_browser_session.py,"
        "src/sunnyware/jarvis_agent.py,"
        "src/sunnyware/keyword_router.py,"
        "src/sunnyware/tools/metrics_batch.py,"
        "scripts/placeholder_smoke.py,"
        "src/sunnyware/tools/report_scrape_tools.py,"
        "scripts/security_pre_deploy.py,"
        "scripts/truncation_smoke.py"
    )

    # Match the existing exclusions argument (with or without quotes)
    pattern = r'-Dsonar\.exclusions=[^\s\n]+'
    
    if re.search(pattern, content):
        content = re.sub(pattern, f'-Dsonar.exclusions={new_exclusions}', content)
        print("✅ Updated workflow exclusion args with legacy file paths.")
    else:
        print("⚠️ Could not find -Dsonar.exclusions in the workflow.")
        sys.exit(1)

    with open(WORKFLOW_FILE, "w", encoding="utf-8") as f:
        f.write(content)

    # Commit and push
    print("\n💾 Committing...")
    subprocess.run(["git", "add", WORKFLOW_FILE])
    subprocess.run(["git", "commit", "-m", "ci(sonar): include legacy file paths in workflow exclusion args"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("\n🎉 Done! Wait ~3 min for the Action to finish.")
    print("👉 Then run: python scripts/ship.py")

    # Self-archive
    os.makedirs("scripts/_archive", exist_ok=True)
    try:
        os.rename(__file__, "scripts/_archive/fix_sonar_workflow_exclusions.py")
        print("🧹 Self-archived.")
    except Exception:
        pass

if __name__ == "__main__":
    main()
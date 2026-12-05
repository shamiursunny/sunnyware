#!/usr/bin/env python3
"""
setup_sonar_coverage.py - Configures SonarCloud coverage reporting and new code definition.
"""
import os
import sys
import subprocess
from pathlib import Path

# --- 1. Update sonar-project.properties ---
def update_sonar_properties():
    print("⚙️ Updating sonar-project.properties...")
    props_path = Path("sonar-project.properties")
    
    if not props_path.exists():
        print("❌ sonar-project.properties not found. Creating default...")
        props_path.write_text("")

    content = props_path.read_text()
    
    # Add coverage report path if missing
    if "sonar.python.coverage.reportPaths" not in content:
        content += "\nsonar.python.coverage.reportPaths=coverage.xml\n"
        print("✅ Added coverage report path.")
    else:
        print("ℹ️ Coverage report path already exists.")

    # Add new code definition (reference branch) if missing
    if "sonar.newCode.referenceBranch" not in content:
        content += "sonar.newCode.referenceBranch=main\n"
        print("✅ Added new code reference branch (main).")
    else:
        print("ℹ️ New code reference branch already exists.")

    props_path.write_text(content)

# --- 2. Update GitHub Actions Workflow ---
def update_github_workflow():
    print("🔧 Updating GitHub Actions workflow...")
    workflow_path = Path(".github/workflows/sonarcloud.yml")
    
    if not workflow_path.exists():
        print("❌ Workflow file not found. Creating it...")
        workflow_path.parent.mkdir(parents=True, exist_ok=True)
        content = ""
    else:
        content = workflow_path.read_text()

    # Check if pytest with coverage is already in the workflow
    if "pytest --cov" not in content:
        print("✅ Injecting pytest coverage step...")
        # Find the 'Install dependencies' step and add the test step after it
        # We look for a line containing 'pip install' and insert after that block
        lines = content.splitlines()
        new_lines = []
        inserted = False
        for line in lines:
            new_lines.append(line)
            if "pip install" in line and not inserted:
                # We need to find the end of the 'run: |' block to insert after it
                # For simplicity, we'll insert a new step right after the current step ends.
                # A more robust way is to find the 'SonarCloud Scan' step and insert before it.
                pass

        # More reliable: find the 'SonarCloud Scan' step and insert before it
        if "- name: SonarCloud Scan" in content:
            # Find the index of the SonarCloud Scan step
            scan_index = content.find("- name: SonarCloud Scan")
            # Find the start of the line (to insert before the '-')
            line_start = content.rfind("\n", 0, scan_index) + 1
            
            # Build the new step
            test_step = """\
      - name: Run tests with coverage
        run: |
          pip install pytest pytest-cov
          pytest --cov=src --cov-report=xml --cov-report=term-missing
"""
            content = content[:line_start] + test_step + content[line_start:]
            print("✅ Inserted pytest coverage step before SonarCloud Scan.")
        else:
            print("⚠️ Could not find 'SonarCloud Scan' step. Please manually add the coverage step.")
    else:
        print("ℹ️ pytest coverage step already exists.")

    workflow_path.write_text(content)

# --- 3. Trigger a second analysis (Optional but recommended) ---
def trigger_second_analysis():
    print("🔄 To trigger the quality gate computation, push a small change and re-run the workflow.")
    print("   For example: `git commit --allow-empty -m 'ci: trigger sonar analysis' && git push`")

# --- Main Execution ---
if __name__ == "__main__":
    print("🚀 Starting SonarCloud Coverage & Quality Gate Setup...")
    try:
        update_sonar_properties()
        update_github_workflow()
        trigger_second_analysis()
        print("\n🎉 Setup complete!")
        print("   Next steps:")
        print("   1. Commit and push the updated sonar-project.properties and .github/workflows/sonarcloud.yml.")
        print("   2. The GitHub Action will run pytest and upload coverage to SonarCloud.")
        print("   3. Once the second analysis completes, the quality gate will be computed.")
        print("   4. Address the 47 security and 240 reliability issues shown in the dashboard.")
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)
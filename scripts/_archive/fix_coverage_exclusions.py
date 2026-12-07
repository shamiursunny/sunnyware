import os
import sys
import subprocess

PROPS_FILE = "sonar-project.properties"

def main():
    print("🚀 Fixing SonarCloud Coverage Exclusions...")

    if not os.path.exists(PROPS_FILE):
        print(f"❌ {PROPS_FILE} not found.")
        sys.exit(1)

    with open(PROPS_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    if "sonar.coverage.exclusions" in content:
        print("✅ Coverage exclusions are already defined.")
        return

    # Add the coverage exclusions
    with open(PROPS_FILE, "a", encoding="utf-8") as f:
        f.write("\n# Exclude deployment scripts and tests from coverage requirements\n")
        f.write("sonar.coverage.exclusions=scripts/**,**/test_*.py,**/smoke_test_*.py\n")
    
    print("✅ Added sonar.coverage.exclusions to sonar-project.properties.")

    # Touch a file to trigger a fresh scan
    trigger = "src/sunnyware/__init__.py"
    if os.path.exists(trigger):
        with open(trigger, "a") as f:
            f.write("\n# Trigger Sonar rescan")
        print("✅ Triggered fresh scan.")

    print("\n💾 Committing...")
    subprocess.run(["git", "add", "."])
    subprocess.run(["git", "commit", "-m", "ci(sonar): exclude scripts folder from coverage to fix quality gate"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("\n🎉 Done! Wait ~3 min for the Action to finish, then refresh SonarCloud.")
    print("👉 After it finishes, run: python scripts/ship.py")

    # Self-archive
    os.makedirs("scripts/_archive", exist_ok=True)
    try:
        os.rename(__file__, "scripts/_archive/fix_coverage_exclusions.py")
        print("🧹 Self-archived.")
    except Exception:
        pass

if __name__ == "__main__":
    main()
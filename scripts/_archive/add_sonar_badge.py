import os
import sys
import subprocess

README_FILE = "README.md"

# The badge Markdown, formatted to link to the project overview
SONAR_BADGE = (
    "### 🔍 Third-Party Code Verification\n\n"
    "[![SonarCloud Quality Gate]"
    "(https://sonarcloud.io/api/project_badges/measure?project=shamiursunny_sunnyware&metric=alert_status)]"
    "(https://sonarcloud.io/project/overview?id=shamiursunny_sunnyware)\n\n"
    "This project is continuously analyzed by **SonarCloud** for Security, Reliability, and Maintainability. "
    "Click the badge above to view the live, independent verification dashboard.\n\n"
)

def main():
    print("🚀 Adding SonarCloud verification badge to README...")

    if not os.path.exists(README_FILE):
        print(f"❌ {README_FILE} not found.")
        sys.exit(1)

    with open(README_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # Check if the badge is already present
    if "SonarCloud Quality Gate" in content:
        print("✅ SonarCloud badge already exists in README. Skipping.")
        return

    # Insert the badge right after the YAML frontmatter (if it exists)
    # The frontmatter ends with a second '---'
    if content.startswith("---"):
        # Find the end of the frontmatter
        parts = content.split("---", 2)
        if len(parts) >= 3:
            # Reconstruct: --- (frontmatter) --- \n\n (badge) \n (rest of file)
            new_content = f"---{parts[1]}---\n\n{SONAR_BADGE}\n{parts[2].lstrip()}"
        else:
            # Fallback if frontmatter is malformed
            new_content = SONAR_BADGE + content
    else:
        # No frontmatter, just prepend
        new_content = SONAR_BADGE + content

    with open(README_FILE, "w", encoding="utf-8") as f:
        f.write(new_content)

    print("✅ Successfully added SonarCloud verification badge to README.md.")

    # Commit and push
    print("\n💾 Committing...")
    subprocess.run(["git", "add", README_FILE])
    subprocess.run(["git", "commit", "-m", "docs: add SonarCloud third-party verification badge to README"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("\n🎉 Done! The badge will appear on GitHub momentarily.")
    print("👉 To deploy the updated README to Hugging Face, run: python scripts/ship.py")

    # Self-archive
    os.makedirs("scripts/_archive", exist_ok=True)
    try:
        os.rename(__file__, "scripts/_archive/add_sonar_badge.py")
        print("🧹 Self-archived.")
    except Exception:
        pass

if __name__ == "__main__":
    main()
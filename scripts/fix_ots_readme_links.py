import os
import sys
import re
import subprocess

SHIP_FILE = "scripts/ship.py"
README_FILE = "README.md"

def update_ship_script():
    print("🔧 Updating ship.py to generate proper OTS links...")
    if not os.path.exists(SHIP_FILE):
        print(f"❌ {SHIP_FILE} not found.")
        return

    with open(SHIP_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # The old markdown template in ship.py
    old_template = """        *   **Latest Proof File:** [Download .ots file](proofs/ots_snapshot.txt.ots)
        *   **Snapshot SHA-256:** `{hex_hash}`
        *   **How to Verify:** Drag and drop the `.ots` file into [OpenTimestamps.org](https://opentimestamps.org/)."""

    # The new template
    new_template = """        *   **Original Snapshot File:** [Download ots_snapshot.txt](proofs/ots_snapshot.txt)
        *   **Blockchain Receipt:** [Download ots_snapshot.txt.ots](proofs/ots_snapshot.txt.ots)
        *   **Snapshot SHA-256:** `{hex_hash}`
        *   **How to Verify:** Download both files above, then drag and drop **both** into [OpenTimestamps.org](https://opentimestamps.org/)."""

    if old_template in content:
        content = content.replace(old_template, new_template)
        with open(SHIP_FILE, "w", encoding="utf-8") as f:
            f.write(content)
        print("✅ Updated the OTS markdown template in ship.py.")
    elif "Original Snapshot File:" in content:
        print("✅ ship.py already updated.")
    else:
        print("⚠️ Could not find the exact template in ship.py. You may need to edit it manually.")

def update_readme():
    print("🔧 Updating current README.md...")
    if not os.path.exists(README_FILE):
        return

    with open(README_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    old_readme_section = """*   **Latest Proof File:** [Download .ots file](proofs/ots_snapshot.txt.ots)
*   **Snapshot SHA-256:** `d7bffcf781c31d507d11c29aa719466280545a2c7cf3b4b08ed3a25da68a215f`
*   **How to Verify:** Drag and drop the `.ots` file into [OpenTimestamps.org](https://opentimestamps.org/)."""

    # Use regex to match the hash dynamically, just in case it changed
    pattern = r"\*   \*\*Latest Proof File:\*\* \[Download \.ots file\]\(proofs/ots_snapshot\.txt\.ots\)\n\*   \*\*Snapshot SHA-256:\*\* `([a-f0-9]+)`\n\*   \*\*How to Verify:\*\* Drag and drop the `\.ots` file into \[OpenTimestamps\.org\]\(https://opentimestamps\.org/\)\."

    match = re.search(pattern, content)
    if match:
        hex_hash = match.group(1)
        new_readme_section = f"""*   **Original Snapshot File:** [Download ots_snapshot.txt](proofs/ots_snapshot.txt)
*   **Blockchain Receipt:** [Download ots_snapshot.txt.ots](proofs/ots_snapshot.txt.ots)
*   **Snapshot SHA-256:** `{hex_hash}`
*   **How to Verify:** Download both files above, then drag and drop **both** into [OpenTimestamps.org](https://opentimestamps.org/)."""
        
        content = content.replace(match.group(0), new_readme_section)
        with open(README_FILE, "w", encoding="utf-8") as f:
            f.write(content)
        print("✅ Updated the current README.md with links to both files.")
    elif "Original Snapshot File:" in content:
        print("✅ README.md already updated.")
    else:
        print("⚠️ Could not find the OTS section in README.md to replace.")

def main():
    print("🚀 Fixing OpenTimestamps verification links...\n")
    
    update_ship_script()
    update_readme()

    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", SHIP_FILE, README_FILE])
    subprocess.run(["git", "commit", "-m", "docs: link both snapshot and receipt for OTS verification"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("\n🎉 Done! Refresh GitHub to see the new links.")
    print("👉 To deploy to Hugging Face, run: python scripts/ship.py")

if __name__ == "__main__":
    main()
import os
import re
import sys
import subprocess

SHIP_FILE = "scripts/ship.py"

def main():
    print("🔧 Robustly updating ship.py OTS template...")

    if not os.path.exists(SHIP_FILE):
        print(f"❌ {SHIP_FILE} not found.")
        sys.exit(1)

    with open(SHIP_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # Check if already fixed
    if "Original Snapshot File" in content:
        print("✅ ship.py already updated.")
        return

    # Try multiple possible patterns (flexible regex)
    # Pattern 1: Look for the exact block with hex_hash placeholder
    patterns_to_try = [
        # Pattern A: Standard markdown with "Latest Proof File"
        (
            r'(\s+)\*\s+\*\*Latest Proof File:\*\*\s+\[Download \.ots file\]\(proofs/ots_snapshot\.txt\.ots\)\n\s+\*\s+\*\*Snapshot SHA-256:\*\*\s+`?\{hex_hash\}`?\n\s+\*\s+\*\*How to Verify:\*\*\s+Drag and drop[^\n]+',
            lambda m: f"""{m.group(1)}*   **Original Snapshot File:** [Download ots_snapshot.txt](proofs/ots_snapshot.txt)
{m.group(1)}*   **Blockchain Receipt:** [Download ots_snapshot.txt.ots](proofs/ots_snapshot.txt.ots)
{m.group(1)}*   **Snapshot SHA-256:** `{{hex_hash}}`
{m.group(1)}*   **How to Verify:** Download both files above, then drag and drop **both** into [OpenTimestamps.org](https://opentimestamps.org/)."""
        ),
        # Pattern B: With markdown header "### ⛓️ Verifiable Blockchain Integrity"
        (
            r'(###\s+⛓️\s+Verifiable Blockchain Integrity.*?\n.*?)\n(\s+)\*\s+\*\*Latest Proof File:\*\*\s+\[Download \.ots file\]\([^)]+\)\n\s+\*\s+\*\*Snapshot SHA-256:\*\*\s+`?\{hex_hash\}`?\n\s+\*\s+\*\*How to Verify:\*\*\s+[^\n]+',
            lambda m: f"""{m.group(1)}

{m.group(2)}*   **Original Snapshot File:** [Download ots_snapshot.txt](proofs/ots_snapshot.txt)
{m.group(2)}*   **Blockchain Receipt:** [Download ots_snapshot.txt.ots](proofs/ots_snapshot.txt.ots)
{m.group(2)}*   **Snapshot SHA-256:** `{{hex_hash}}`
{m.group(2)}*   **How to Verify:** Download both files above, then drag and drop **both** into [OpenTimestamps.org](https://opentimestamps.org/)."""
        ),
    ]

    patched = False
    for pattern, replacement in patterns_to_try:
        if re.search(pattern, content, re.DOTALL):
            content = re.sub(pattern, replacement, content, count=1, flags=re.DOTALL)
            print(f"✅ Patched ship.py using pattern match.")
            patched = True
            break

    if not patched:
        # Fallback: Find the "Latest Proof File" line and its surroundings using a simpler approach
        print("⚠️ Complex regex didn't match, trying simple string replacement...")
        
        # Try direct string replacement with any whitespace variation
        old_block_start = "**Latest Proof File:**"
        
        if old_block_start in content:
            # Find the line and replace just the bullet point lines
            lines = content.split("\n")
            new_lines = []
            for i, line in enumerate(lines):
                if "**Latest Proof File:**" in line:
                    # Extract indentation
                    indent = line[:len(line) - len(line.lstrip())]
                    new_lines.append(f"{indent}*   **Original Snapshot File:** [Download ots_snapshot.txt](proofs/ots_snapshot.txt)")
                    new_lines.append(f"{indent}*   **Blockchain Receipt:** [Download ots_snapshot.txt.ots](proofs/ots_snapshot.txt.ots)")
                    print("✅ Replaced 'Latest Proof File' line.")
                elif "**Snapshot SHA-256:**" in line:
                    new_lines.append(line)  # keep as is
                elif "**How to Verify:**" in line and "Drag and drop" in line:
                    indent = line[:len(line) - len(line.lstrip())]
                    new_lines.append(f"{indent}*   **How to Verify:** Download both files above, then drag and drop **both** into [OpenTimestamps.org](https://opentimestamps.org/).")
                    print("✅ Updated 'How to Verify' line.")
                else:
                    new_lines.append(line)
            content = "\n".join(new_lines)
            patched = True

    if not patched:
        print("❌ Could not find any matching template in ship.py.")
        print("🔍 Showing relevant lines around 'Latest Proof File':")
        lines = content.split("\n")
        for i, line in enumerate(lines):
            if "Latest Proof" in line or "Snapshot SHA" in line or "How to Verify" in line:
                print(f"  Line {i+1}: {line}")
        sys.exit(1)

    with open(SHIP_FILE, "w", encoding="utf-8") as f:
        f.write(content)

    print("\n💾 Committing...")
    subprocess.run(["git", "add", SHIP_FILE])
    subprocess.run(["git", "commit", "-m", "fix(ship): update OTS template to link both files"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("\n🎉 Done! ship.py will now generate the correct links on every deploy.")
    print("👉 Run: python scripts/ship.py")

    # Self-archive
    os.makedirs("scripts/_archive", exist_ok=True)
    try:
        os.rename(__file__, "scripts/_archive/fix_ship_ots_template.py")
        print("🧹 Self-archived.")
    except Exception:
        pass

if __name__ == "__main__":
    main()
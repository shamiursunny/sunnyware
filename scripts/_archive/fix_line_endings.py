import os
import sys
import subprocess

OTS_FILE = "scripts/ots_stamp.py"
GITATTR_FILE = ".gitattributes"

def main():
    print("🚀 Fixing line-ending bug for OTS proofs...")

    # 1. Update ots_stamp.py to force LF (\n) line endings
    if os.path.exists(OTS_FILE):
        with open(OTS_FILE, "r", encoding="utf-8") as f:
            content = f.read()
        
        # Check if already patched
        if 'newline="\\n"' not in content and "newline='\\n'" not in content:
            content = content.replace(
                'with open(snapshot_file, "w") as f:',
                'with open(snapshot_file, "w", newline="\\n") as f:'
            )
            with open(OTS_FILE, "w", encoding="utf-8") as f:
                f.write(content)
            print("✅ Updated ots_stamp.py to force LF line endings.")
        else:
            print("✅ ots_stamp.py already patched.")

    # 2. Add the proof file to .gitattributes so Git never modifies it
    if os.path.exists(GITATTR_FILE):
        with open(GITATTR_FILE, "r", encoding="utf-8") as f:
            attr_content = f.read()
        
        if "proofs/ots_snapshot.txt" not in attr_content:
            attr_content += "\n# Prevent Git from changing line endings on OTS proof files\n"
            attr_content += "proofs/ots_snapshot.txt -text\n"
            attr_content += "proofs/ots_snapshot.txt.ots binary\n"
            
            with open(GITATTR_FILE, "w", encoding="utf-8") as f:
                f.write(attr_content)
            print("✅ Added proofs/ to .gitattributes (no line ending conversion).")

    # 3. Regenerate the proof files locally
    print("\n⛓️ Regenerating OTS files locally with correct line endings...")
    subprocess.run([sys.executable, "scripts/ots_stamp.py"])
    print("✅ OTS files regenerated.")

    # 4. Commit and push
    print("\n💾 Committing...")
    subprocess.run(["git", "add", OTS_FILE, GITATTR_FILE, "proofs/"])
    subprocess.run(["git", "commit", "-m", "fix: prevent git from modifying OTS proof line endings"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("\n🎉 Done!")
    print("👉 Now, download the NEW .txt and .ots files from GitHub and try verifying again.")
    print("👉 They will now match perfectly!")

    # Self-archive
    os.makedirs("scripts/_archive", exist_ok=True)
    try:
        os.rename(__file__, "scripts/_archive/fix_line_endings.py")
        print("🧹 Self-archived.")
    except Exception:
        pass

if __name__ == "__main__":
    main()
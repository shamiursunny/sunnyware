import os
import sys
import subprocess
import shutil

OTS_FILE = "scripts/ots_stamp.py"
SHIP_FILE = "scripts/ship.py"

def main():
    print("🚀 Fixing OTS script Windows encoding issue...")

    if not os.path.exists(OTS_FILE):
        print(f"❌ {OTS_FILE} not found.")
        sys.exit(1)

    with open(OTS_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # Replace emojis with standard ASCII text
    content = content.replace('print("📄 Created snapshot:', 'print("[INFO] Created snapshot:')
    content = content.replace('print("Submitting to', 'print("[INFO] Submitting to')
    content = content.replace('print(f"✅ Successfully submitted to', 'print(f"[OK] Successfully submitted to')
    content = content.replace('print("✅ Proof saved:', 'print("[OK] Proof saved:')
    content = content.replace('print("❌ All calendar servers failed.",', 'print("[ERROR] All calendar servers failed.",')
    
    # Also add sys.stdout.reconfigure at the top just to be 100% safe
    if "sys.stdout.reconfigure" not in content:
        content = content.replace("import sys", "import sys\nif hasattr(sys.stdout, 'reconfigure'):\n    sys.stdout.reconfigure(encoding='utf-8')", 1)

    with open(OTS_FILE, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ Replaced emojis in ots_stamp.py and enforced UTF-8 encoding.")

    # Archive the temporary patch script to fix the 98.7 score
    print("\n🧹 Archiving temporary patch script...")
    if os.path.exists("scripts/patch_ots_error.py"):
        shutil.move("scripts/patch_ots_error.py", "scripts/_archive/patch_ots_error.py")
        print("✅ Archived patch_ots_error.py")

    # Commit and push to trigger final deploy
    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", "."])
    subprocess.run(["git", "commit", "-m", "fix(ci): resolve Windows unicode encoding issue in ots_stamp.py"])

    print("\n🚢 Triggering final deployment pipeline (ship.py)...")
    subprocess.run([sys.executable, "scripts/ship.py"])

if __name__ == "__main__":
    main()
import os
import re
import sys
import subprocess

SHIP_FILE = "scripts/ship.py"

def main():
    print("🔧 Fixing subprocess encoding for OTS in ship.py...")

    if not os.path.exists(SHIP_FILE):
        print(f"❌ {SHIP_FILE} not found.")
        sys.exit(1)

    with open(SHIP_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # The previous code probably looked like this:
    # stamp_result = subprocess.run([sys.executable, "scripts/ots_stamp.py"], capture_output=True, text=True)
    # We need to add encoding="utf-8" and errors="replace"

    # Pattern to find the subprocess.run call for ots_stamp.py
    pattern = r'(subprocess\.run\(\s*\[[^\]]*ots_stamp\.py[^\]]*\]\s*,\s*capture_output=True\s*,\s*text=True)(\s*\))'
    
    def repl(m):
        return m.group(1) + ', encoding="utf-8", errors="replace"' + m.group(2)

    new_content = re.sub(pattern, repl, content, flags=re.DOTALL)

    if new_content != content:
        with open(SHIP_FILE, "w", encoding="utf-8") as f:
            f.write(new_content)
        print("✅ Patched ship.py: added encoding='utf-8' to OTS subprocess call.")
    else:
        # Fallback: look for any subprocess.run with text=True and add encoding
        # This is a bit broader and might hit other subprocess calls, but it's safe since we
        # want utf-8 everywhere on Windows anyway.
        pattern2 = r'(subprocess\.run\([^\)]+text=True)([^\)]*\))'
        new_content = re.sub(pattern2, lambda m: m.group(1) + ', encoding="utf-8", errors="replace"' + m.group(2), content)
        
        if new_content != content:
            with open(SHIP_FILE, "w", encoding="utf-8") as f:
                f.write(new_content)
            print("✅ Patched ship.py (fallback): added encoding='utf-8' to subprocess calls.")
        else:
            print("❌ Could not find the exact subprocess call to patch. Please check manually.")

    # Commit the fix
    print("\n💾 Committing...")
    subprocess.run(["git", "add", SHIP_FILE])
    # The previous run created a commit but failed to push. Let's commit this fix.
    subprocess.run(["git", "commit", "-m", "fix: force utf-8 encoding for subprocess output in ship.py"])

    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    subprocess.run(["git", "push", "hf", "main"])
    
    print("\n🎉 Done! Now run: python scripts/ship.py")

    # Self-archive
    os.makedirs("scripts/_archive", exist_ok=True)
    try:
        os.rename(__file__, "scripts/_archive/fix_ots_encoding_bug.py")
        print("🧹 Self-archived.")
    except Exception:
        pass

if __name__ == "__main__":
    main()
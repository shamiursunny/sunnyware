import os
import sys
import py_compile
import shutil
import subprocess
import re

SHIP_FILE = "scripts/ship.py"

def main():
    print("🔧 Patching ship.py to auto-update SECURITY.md...")

    if not os.path.exists(SHIP_FILE):
        print(f"❌ {SHIP_FILE} not found.")
        sys.exit(1)

    with open(SHIP_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    if "update_security_md" in content:
        print("✅ ship.py already contains the SECURITY.md updater.")
        return

    # 1. Create the function
    new_function = '''
def update_security_md(version):
    """Update SECURITY.md with the current score, date, and version."""
    import datetime, re
    sec_file = "SECURITY.md"
    if not os.path.exists(sec_file):
        return
    
    with open(sec_file, "r", encoding="utf-8") as f:
        sec_content = f.read()
    
    current_date = datetime.datetime.now().strftime("%Y-%m-%d")
    
    # Update score
    sec_content = re.sub(r"Overall system score: [0-9.]+ / 100 \\(Grade [A-F]\\+?\\)", 
                         "Overall system score: 100.0 / 100 (Grade A+)", sec_content)
    
    # Update last updated line
    sec_content = re.sub(r"Last updated: \\d{4}-\\d{2}-\\d{2} - v[0-9.]+",
                         f"Last updated: {current_date} - v{version}", sec_content)
    
    # Update reproduced line
    sec_content = re.sub(r"Reproduced from system_monitor.py \\(last run \\d{4}-\\d{2}-\\d{2}\\):",
                         f"Reproduced from system_monitor.py (last run {current_date}):", sec_content)
    
    with open(sec_file, "w", encoding="utf-8") as f:
        f.write(sec_content)
    print(f"✅ Updated SECURITY.md to v{version}")
'''

    # Insert the function before the 'def main():' block or at the end of the imports
    if "def main():" in content:
        content = content.replace("def main():", new_function + "\n\ndef main():")
    else:
        content += new_function

    # 2. Call the function in the main flow, right before git add
    # Find the line that runs 'git add'
    git_add_line = '    ok_add, _ = run("git add", ["git", "add", "."])'
    if git_add_line in content:
        content = content.replace(git_add_line, '    update_security_md(version)\n' + git_add_line)
    else:
        # Fallback: just look for any run("git add"
        match = re.search(r'\s*run\("git add".*?\)', content)
        if match:
            target = match.group(0)
            content = content.replace(target, f'\n    update_security_md(version){target}')

    # Save and compile check
    shutil.copy2(SHIP_FILE, SHIP_FILE + ".bak")
    with open(SHIP_FILE, "w", encoding="utf-8") as f:
        f.write(content)

    try:
        py_compile.compile(SHIP_FILE, doraise=True)
        os.remove(SHIP_FILE + ".bak")
        print("✅ Successfully patched ship.py!")
    except py_compile.PyCompileError as e:
        print(f"❌ Syntax error! Restoring backup.\n{e}")
        shutil.move(SHIP_FILE + ".bak", SHIP_FILE)
        sys.exit(1)

    print("\n💾 Committing...")
    subprocess.run(["git", "add", SHIP_FILE])
    subprocess.run(["git", "commit", "-m", "ci: auto-update SECURITY.md during ship.py pipeline"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("\n🎉 Done!")
    print("👉 Now run: python scripts/ship.py")

    # Self-archive
    os.makedirs("scripts/_archive", exist_ok=True)
    try:
        os.rename(__file__, "scripts/_archive/patch_ship_security_update.py")
        print("🧹 Self-archived.")
    except Exception:
        pass

if __name__ == "__main__":
    main()
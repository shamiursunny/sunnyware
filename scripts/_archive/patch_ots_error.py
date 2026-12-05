import os
import sys
import py_compile
import shutil

SHIP_FILE = "scripts/ship.py"
BACKUP_FILE = SHIP_FILE + ".tmpbak"

def main():
    print("🔧 Patching ship.py to show OTS errors...")

    if not os.path.exists(SHIP_FILE):
        print(f"❌ {SHIP_FILE} not found.")
        sys.exit(1)

    with open(SHIP_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # Check if already patched
    if "❌ OTS Error Details:" in content:
        print("✅ ship.py is already patched.")
        return

    # The exact string we need to find
    old_string = 'if stamp_result.returncode == 0 and "SHA256_HASH=" in stamp_result.stdout:'
    
    # The new replacement string
    new_string = '''if stamp_result.returncode != 0:
        print("❌ OTS Error Details:")
        print(stamp_result.stderr)
    if stamp_result.returncode == 0 and "SHA256_HASH=" in stamp_result.stdout:'''

    if old_string not in content:
        print("❌ Could not find the exact OTS block in ship.py.")
        sys.exit(1)

    # Create backup and replace
    shutil.copy2(SHIP_FILE, BACKUP_FILE)
    new_content = content.replace(old_string, new_string)

    # Compile check
    with open(SHIP_FILE, 'w', encoding='utf-8') as f:
        f.write(new_content)

    try:
        py_compile.compile(SHIP_FILE, doraise=True)
        os.remove(BACKUP_FILE)
        print("✅ Successfully patched ship.py! It will now print OTS errors.")
    except py_compile.PyCompileError as e:
        print("❌ Syntax error! Restoring backup.")
        print(e)
        shutil.move(BACKUP_FILE, SHIP_FILE)
        sys.exit(1)

if __name__ == "__main__":
    main()
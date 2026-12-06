import os
import sys
import py_compile
import shutil
import re

SHIP_FILE = "scripts/ship.py"

TIMESTAMP_FUNC = r'''
def update_readme_timestamp():
    """Update the README with the current UTC timestamp."""
    import datetime
    import re
    readme_path = "README.md"
    if not os.path.exists(readme_path):
        return

    with open(readme_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Format: Last updated: 2026-12-06T07:04:00Z
    timestamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ts_str = f"Last updated: {timestamp}"

    # Check if the timestamp already exists and replace it, or add it to the top
    if "Last updated:" in content:
        content = re.sub(r'Last updated: \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', ts_str, content)
    else:
        content = f"{ts_str}\n\n{content}"

    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"✅ Updated README timestamp to {timestamp}")
'''

def main():
    print("🛠️ Fixing ship.py and adding README timestamp...")

    if not os.path.exists(SHIP_FILE):
        print(f"❌ Error: {SHIP_FILE} not found.")
        sys.exit(1)

    with open(SHIP_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. FIX THE BROKEN REGEX from the previous script
    broken_str = r"""            readme_content = re.sub(r'
### ⛓️ Verifiable Blockchain Integrity.*?(?=
###|\Z)', '', readme_content, flags=re.DOTALL)"""

    fixed_str = r"""            readme_content = re.sub(r'\n### ⛓️ Verifiable Blockchain Integrity.*?(?=\n###|\Z)', '', readme_content, flags=re.DOTALL)"""

    if broken_str in content:
        content = content.replace(broken_str, fixed_str)
        print("✅ Fixed the broken regex string literal in ship.py.")
    else:
        print("⚠️ Could not find the exact broken string. Will proceed and try to compile.")

    # 2. Inject the timestamp function if missing
    if "update_readme_timestamp" not in content:
        lines = content.splitlines()
        insert_idx = 0
        for i, line in enumerate(lines):
            if line.startswith("import ") or line.startswith("from "):
                insert_idx = i + 1
        
        lines.insert(insert_idx, TIMESTAMP_FUNC)
        content = "\n".join(lines)

        # Inject the call before git add
        match = re.search(r'\s*run\("git add".*?\)', content)
        if match:
            target_str = match.group(0)
            new_call = f'\n    # --- Update README Timestamp ---\n    update_readme_timestamp()\n{target_str}'
            content = content.replace(target_str, new_call, 1)
            print("✅ Injected timestamp update call before git add step.")
        else:
            print("⚠️ Could not find 'git add' step. Please manually add update_readme_timestamp().")
    else:
        print("✅ Timestamp logic already exists.")

    # 3. Compile check
    temp_file = SHIP_FILE + ".new"
    with open(temp_file, 'w', encoding='utf-8') as f:
        f.write(content)

    print("🔍 Checking for syntax errors...")
    try:
        py_compile.compile(temp_file, doraise=True)
        shutil.move(temp_file, SHIP_FILE)
        print("✨ Successfully fixed and updated ship.py.")
    except py_compile.PyCompileError as e:
        print("❌ Syntax error detected! Aborting to prevent breaking the system.")
        print(e)
        os.remove(temp_file)
        sys.exit(1)

    print("\n🎉 Setup complete! You can now run: python scripts/ship.py")

if __name__ == "__main__":
    main()
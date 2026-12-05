#!/usr/bin/env python3
"""
setup_ots_ship.py - Injects OpenTimestamps stamping into ship.py
"""
import os
import sys
import subprocess
import shutil
from pathlib import Path

SHIP_FILE = "scripts/ship.py"
OTS_SCRIPT = "scripts/ots_stamp.py"

# --- 1. Create the OTS stamping script if it doesn't exist ---
def create_ots_script():
    if not os.path.exists(OTS_SCRIPT):
        content = '''#!/usr/bin/env python3
import subprocess
import sys
from pathlib import Path
from datetime import datetime

def main():
    # Get the latest commit hash
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    
    # Create a snapshot file with the commit and timestamp
    snapshot_file = Path("reports/ots_snapshot.txt")
    snapshot_file.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.utcnow().isoformat()
    snapshot_file.write_text(f"Commit: {commit}\\nTimestamp: {timestamp}\\n")
    
    print(f"📄 Created snapshot: {snapshot_file}")
    
    # Stamp the file with OpenTimestamps
    try:
        subprocess.run(["ots", "stamp", str(snapshot_file)], check=True)
        print(f"✅ Stamped {snapshot_file}. Proof: {snapshot_file}.ots")
    except FileNotFoundError:
        print("❌ OpenTimestamps client (ots) not found. Install it with: pip install opentimestamps-client")
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        print(f"❌ OpenTimestamps stamping failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
'''
        with open(OTS_SCRIPT, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"✅ Created {OTS_SCRIPT}")

# --- 2. Inject the OTS call into ship.py ---
def modify_ship():
    print("🔧 Modifying ship.py to include OpenTimestamps...")
    
    if not os.path.exists(SHIP_FILE):
        print(f"❌ {SHIP_FILE} not found. Aborting.")
        sys.exit(1)

    with open(SHIP_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    if "run_ots_stamp" in content:
        print("✅ ship.py already contains OpenTimestamps logic. Skipping.")
        return

    # Create backup
    shutil.copy2(SHIP_FILE, SHIP_FILE + ".bak")

    # Inject the function near the top (after imports)
    ots_func = '''
def run_ots_stamp():
    """Run the OpenTimestamps stamping script."""
    import subprocess, sys, os
    try:
        # Check if ots is installed
        import shutil
        if not shutil.which("ots"):
            print("⚠️ OpenTimestamps client (ots) not installed. Skipping.")
            return False
            
        subprocess.run([sys.executable, "scripts/ots_stamp.py"], check=True)
        print("✅ OpenTimestamps blockchain proof generated.")
        return True
    except subprocess.CalledProcessError as e:
        print(f"⚠️ OpenTimestamps stamping failed: {e}")
        return False
'''
    
    # Insert after the last import statement
    lines = content.splitlines()
    insert_idx = 0
    for i, line in enumerate(lines):
        if line.startswith("import ") or line.startswith("from "):
            insert_idx = i + 1
    
    lines.insert(insert_idx, ots_func)
    content = "\n".join(lines)

    # Inject the call right after the git tag step
    # Look for the line where git tag is executed
    tag_step_line = 'ok_tag, _ = run("git tag", ["git", "tag", "-a", "v" + version, "-m", "Release v" + version])'
    
    if tag_step_line in content:
        ots_call = '''
    # --- OpenTimestamps Blockchain Integration ---
    print("\\n======================================================================")
    print("  > OpenTimestamps Blockchain Stamping")
    print("======================================================================")
    run_ots_stamp()
'''
        content = content.replace(tag_step_line, tag_step_line + "\n" + ots_call)
        print("✅ Injected OpenTimestamps call after git tag step.")
    else:
        print("⚠️ Could not find 'git tag' step in ship.py. OpenTimestamps will not run automatically.")
        print("   You may need to manually add 'run_ots_stamp()' to your ship.py script.")

    with open(SHIP_FILE, "w", encoding="utf-8") as f:
        f.write(content)
    
    os.remove(SHIP_FILE + ".bak")
    print(f"✅ Successfully updated {SHIP_FILE}")

if __name__ == "__main__":
    print("🚀 Setting up OpenTimestamps integration...")
    create_ots_script()
    modify_ship()
    print("\n🎉 Setup complete!")
    print("👉 Next steps:")
    print("   1. Ensure OpenTimestamps is installed: pip install opentimestamps-client")
    print("   2. Commit the changes: git add . && git commit -m 'ci: add opentimestamps blockchain anchoring'")
    print("   3. Run a deployment: python scripts/ship.py")
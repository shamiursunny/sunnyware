import os
import sys
import shutil
import re

OTS_SCRIPT = "scripts/ots_stamp.py"
SHIP_FILE = "scripts/ship.py"

# 1. New OTS script that writes to proofs/ and outputs the hash
NEW_OTS_CODE = '''#!/usr/bin/env python3
import hashlib
import os
import sys
from datetime import datetime

try:
    from opentimestamps.calendar import RemoteCalendar
    from opentimestamps.core.op import OpSHA256
    from opentimestamps.core.serialize import StreamSerializationContext
    from opentimestamps.core.timestamp import DetachedTimestampFile, Timestamp
except ImportError:
    print("❌ The 'opentimestamps' library is missing.")
    sys.exit(1)

def main():
    # Ensure the proofs directory exists and is tracked
    proof_dir = "proofs"
    os.makedirs(proof_dir, exist_ok=True)
    snapshot_file = os.path.join(proof_dir, "ots_snapshot.txt")
    
    commit = "unknown"
    try:
        import subprocess
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        pass

    timestamp = datetime.utcnow().isoformat()
    with open(snapshot_file, "w") as f:
        f.write(f"Commit: {commit}\\nTimestamp: {timestamp}\\n")
    print(f"📄 Created snapshot: {snapshot_file}")

    with open(snapshot_file, "rb") as f:
        file_bytes = f.read()
    sha256 = hashlib.sha256(file_bytes).digest()
    hex_hash = hashlib.sha256(file_bytes).hexdigest()

    stamp = Timestamp(sha256)
    dtf = DetachedTimestampFile(OpSHA256(), stamp)

    calendars = ["https://ots.btc.catallaxy.com", "https://a.calendar.opentimestamps.org"]
    submitted = False
    for cal_url in calendars:
        try:
            print(f"Submitting to {cal_url} ...")
            cal = RemoteCalendar(cal_url)
            cal_stamp = cal.submit(sha256, timeout=30)
            dtf.timestamp.merge(cal_stamp)
            print(f"✅ Successfully submitted to {cal_url}")
            submitted = True
            break
        except Exception as e:
            print(f"⚠️ Calendar {cal_url} failed: {e}")

    if not submitted:
        print("❌ All calendar servers failed.")
        sys.exit(1)

    out_path = snapshot_file + ".ots"
    with open(out_path, "wb") as f:
        ctx = StreamSerializationContext(f)
        dtf.serialize(ctx)
    
    print(f"✅ Proof saved: {out_path} ({os.path.getsize(out_path)} bytes)")
    print(f"SHA256_HASH={hex_hash}")

if __name__ == "__main__":
    main()
'''

def update_ots_script():
    with open(OTS_SCRIPT, "w", encoding="utf-8") as f:
        f.write(NEW_OTS_CODE)
    print("✅ Updated scripts/ots_stamp.py to save to proofs/ and output hash.")

def modify_ship():
    with open(SHIP_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # Replace the old OTS execution block with a new one that updates README and commits
    old_ots_block = re.search(r'    # --- OpenTimestamps Blockchain Integration ---.*?run_ots_stamp\(\)\n', content, re.DOTALL)
    
    if not old_ots_block:
        print("❌ Could not find the OTS block in ship.py. Make sure it was injected correctly earlier.")
        sys.exit(1)

    new_ots_block = '''    # --- OpenTimestamps Blockchain Integration ---
    print("\\n======================================================================")
    print("  > OpenTimestamps Blockchain Stamping")
    print("======================================================================")
    
    import subprocess
    # Run the stamping script and capture output to get the hash
    stamp_result = subprocess.run([sys.executable, "scripts/ots_stamp.py"], capture_output=True, text=True)
    print(stamp_result.stdout)
    
    if stamp_result.returncode == 0 and "SHA256_HASH=" in stamp_result.stdout:
        hex_hash = [line for line in stamp_result.stdout.splitlines() if line.startswith("SHA256_HASH=")][0].split("=")[1]
        
        # Update README
        readme_path = "README.md"
        if os.path.exists(readme_path):
            with open(readme_path, "r", encoding="utf-8") as f:
                readme_content = f.read()
            
            # Remove old OTS section if it exists
            readme_content = re.sub(r'\n### ⛓️ Verifiable Blockchain Integrity.*?(?=\n###|\Z)', '', readme_content, flags=re.DOTALL)
            
            ots_markdown = f"""
### ⛓️ Verifiable Blockchain Integrity
This deployment is cryptographically anchored to the Bitcoin blockchain using OpenTimestamps.
*   **Latest Proof File:** [Download .ots file](proofs/ots_snapshot.txt.ots)
*   **Snapshot SHA-256:** `{hex_hash}`
*   **How to Verify:** Drag and drop the `.ots` file into [OpenTimestamps.org](https://opentimestamps.org/).
"""
            # Append to README (or insert before the footer)
            readme_content += ots_markdown
            
            with open(readme_path, "w", encoding="utf-8") as f:
                f.write(readme_content)
            print("✅ Appended blockchain proof to README.md")
            
            # Commit the proof and README
            subprocess.run(["git", "add", "proofs/", "README.md"])
            subprocess.run(["git", "commit", "-m", "chore: add blockchain OTS proof and update README"])
    else:
        print("⚠️ OTS stamping failed, continuing without updating README.")
        
'''

    content = content.replace(old_ots_block.group(0), new_ots_block)
    
    with open(SHIP_FILE, "w", encoding="utf-8") as f:
        f.write(content)
    print("✅ Modified ship.py to automatically update README and commit the proof.")

if __name__ == "__main__":
    print("🚀 Setting up OpenTimestamps README integration...")
    update_ots_script()
    modify_ship()
    print("🎉 Done! Next time you run `python scripts/ship.py`, it will update your README automatically.")
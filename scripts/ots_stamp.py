#!/usr/bin/env python3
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
    print("❌ The 'opentimestamps' library is missing. Install it with:")
    print("   pip install opentimestamps")
    sys.exit(1)

def main():
    # 1. Create the snapshot file
    snapshot_file = "reports/ots_snapshot.txt"
    os.makedirs(os.path.dirname(snapshot_file), exist_ok=True)
    
    commit = "unknown"
    try:
        import subprocess
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        pass

    timestamp = datetime.utcnow().isoformat()
    with open(snapshot_file, "w") as f:
        f.write(f"Commit: {commit}\nTimestamp: {timestamp}\n")
    print(f"📄 Created snapshot: {snapshot_file}")

    # 2. Compute SHA-256 hash of the snapshot
    with open(snapshot_file, "rb") as f:
        file_bytes = f.read()
    sha256 = hashlib.sha256(file_bytes).digest()

    # 3. Create the timestamp object
    stamp = Timestamp(sha256)
    dtf = DetachedTimestampFile(OpSHA256(), stamp)

    # 4. Submit to public calendar servers
    calendars = [
        "https://ots.btc.catallaxy.com",
        "https://a.calendar.opentimestamps.org",
        "https://b.calendar.opentimestamps.org",
    ]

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
            continue

    if not submitted:
        print("❌ All calendar servers failed. Could not create proof.")
        sys.exit(1)

    # 5. Save the .ots proof file
    out_path = snapshot_file + ".ots"
    with open(out_path, "wb") as f:
        ctx = StreamSerializationContext(f)
        dtf.serialize(ctx)
    
    print(f"✅ Proof saved: {out_path} ({os.path.getsize(out_path)} bytes)")

if __name__ == "__main__":
    main()
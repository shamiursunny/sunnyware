#!/usr/bin/env python3
import hashlib
import os
import sys
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
from datetime import datetime, timezone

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

    timestamp = datetime.now(timezone.utc).isoformat()
    with open(snapshot_file, "w", newline="\n") as f:
        f.write(f"Commit: {commit}\nTimestamp: {timestamp}\n")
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
            print(f"[OK] Successfully submitted to {cal_url}")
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

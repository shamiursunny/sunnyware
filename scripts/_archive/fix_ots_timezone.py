import os
import sys
import subprocess

OTS_FILE = "scripts/ots_stamp.py"

def main():
    print("🚀 Fixing ots_stamp.py timezone bug...")

    if not os.path.exists(OTS_FILE):
        print(f"❌ {OTS_FILE} not found.")
        sys.exit(1)

    with open(OTS_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # Fix the broken line: datetime.now(datetime.timezone.utc) -> datetime.now(timezone.utc)
    if "datetime.now(datetime.timezone.utc)" in content:
        content = content.replace(
            "datetime.now(datetime.timezone.utc)",
            "datetime.now(timezone.utc)"
        )
        print("✅ Replaced 'datetime.timezone.utc' with 'timezone.utc'")

    # Ensure timezone is imported
    if "from datetime import datetime, timezone" not in content:
        if "from datetime import datetime" in content:
            content = content.replace(
                "from datetime import datetime",
                "from datetime import datetime, timezone"
            )
            print("✅ Updated import to include timezone")
        elif "import datetime" in content:
            content = content.replace(
                "import datetime",
                "import datetime\nfrom datetime import timezone"
            )
            print("✅ Added 'from datetime import timezone'")

    with open(OTS_FILE, "w", encoding="utf-8") as f:
        f.write(content)

    # Verify by compiling
    import py_compile
    try:
        py_compile.compile(OTS_FILE, doraise=True)
        print("✅ Syntax check passed!")
    except py_compile.PyCompileError as e:
        print(f"❌ Syntax error: {e}")
        sys.exit(1)

    # Test the OTS script directly
    print("\n⛓️ Testing OTS stamping...")
    test_result = subprocess.run([sys.executable, OTS_FILE], capture_output=True, text=True)
    if test_result.returncode == 0:
        print("✅ OTS stamping test passed!")
        print(test_result.stdout[-200:])  # Show last part
    else:
        print(f"⚠️ OTS test failed: {test_result.stderr[-300:]}")

    # Commit and push
    print("\n💾 Committing...")
    subprocess.run(["git", "add", "."])
    subprocess.run(["git", "commit", "-m", "fix(ots): correct timezone import in ots_stamp.py"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])

    # Self-archive
    os.makedirs("scripts/_archive", exist_ok=True)
    try:
        os.rename(__file__, "scripts/_archive/fix_ots_timezone.py")
        print("🧹 Self-archived.")
    except Exception:
        pass

    print("\n🎉 Done! Now run: python scripts/ship.py")

if __name__ == "__main__":
    main()
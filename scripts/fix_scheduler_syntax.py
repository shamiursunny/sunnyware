import os
import sys
import py_compile
import shutil
import subprocess

SCHEDULER_FILE = "src/sunnyware/scheduler.py"

def main():
    print("🚀 Fixing syntax error in scheduler.py...")

    if not os.path.exists(SCHEDULER_FILE):
        print(f"❌ {SCHEDULER_FILE} not found.")
        sys.exit(1)

    with open(SCHEDULER_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # The broken string
    broken_code = """        except asyncio.CancelledError:
        raise
            break"""
    
    # The fixed string
    fixed_code = """        except asyncio.CancelledError:
            raise"""

    if broken_code in content:
        content = content.replace(broken_code, fixed_code)
        
        # Create backup
        shutil.copy2(SCHEDULER_FILE, SCHEDULER_FILE + ".bak")
        
        with open(SCHEDULER_FILE, "w", encoding="utf-8") as f:
            f.write(content)
            
        # Check syntax
        try:
            py_compile.compile(SCHEDULER_FILE, doraise=True)
            os.remove(SCHEDULER_FILE + ".bak")
            print("✅ Successfully fixed indentation and passed syntax check!")
        except py_compile.PyCompileError as e:
            print("❌ Still has syntax errors! Restoring backup.")
            print(e)
            shutil.move(SCHEDULER_FILE + ".bak", SCHEDULER_FILE)
            sys.exit(1)
    else:
        print("⚠️ Could not find the exact broken block. Trying generic regex...")
        import re
        content = re.sub(r'except asyncio\.CancelledError:\n\s*raise\n\s*break', 'except asyncio.CancelledError:\n            raise', content)
        with open(SCHEDULER_FILE, "w", encoding="utf-8") as f:
            f.write(content)
        print("✅ Applied generic regex fix.")

    print("\n💾 Committing fix...")
    subprocess.run(["git", "add", SCHEDULER_FILE])
    subprocess.run(["git", "commit", "-m", "fix: repair indentation in scheduler.py"])
    
    print("🎉 Done! You can now run python scripts/ship.py")

if __name__ == "__main__":
    main()
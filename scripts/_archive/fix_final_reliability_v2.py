import os
import sys
import re
import py_compile
import subprocess

API_FILE = "src/sunnyware/api_keys_store.py"
SAAS_FILE = "src/sunnyware/routes/saas.py"

def main():
    print("🚀 Fixing final Reliability issues...\n")

    # 1. Fix api_keys_store.py
    if os.path.exists(API_FILE):
        with open(API_FILE, "r", encoding="utf-8") as f:
            content = f.read()
        
        # SonarCloud: _save expects 1 argument
        old_bug = "_save(KEYS_FILE, keys)"
        if old_bug in content:
            content = content.replace(old_bug, "_save(keys)")
            with open(API_FILE, "w", encoding="utf-8") as f:
                f.write(content)
            print("✅ Fixed: _save() argument mismatch in api_keys_store.py")
    else:
        print(f"⚠️ {API_FILE} not found")

    # 2. Fix saas.py
    if os.path.exists(SAAS_FILE):
        with open(SAAS_FILE, "r", encoding="utf-8") as f:
            content = f.read()
        
        # SonarCloud: time is used before it is defined
        # We need to remove the local 'import time' and put it at the top
        if "import time" not in content.split("\n")[0:15]: # Check if it's already at the top
            content = "import time\n" + content
            
        # Remove the inline import inside the function to clean up the code
        content = content.replace("    import time\n", "")
        
        with open(SAAS_FILE, "w", encoding="utf-8") as f:
            f.write(content)
        print("✅ Fixed: Moved 'import time' to the top of saas.py")

    # 3. Compile Check
    print("\n🔍 Validating syntax...")
    try:
        py_compile.compile(API_FILE, doraise=True)
        py_compile.compile(SAAS_FILE, doraise=True)
        print("✅ Syntax validation passed!")
    except py_compile.PyCompileError as e:
        print(f"❌ Syntax error detected! Aborting to prevent breaking the app.\n{e}")
        sys.exit(1)

    # 4. Commit and Push
    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", API_FILE, SAAS_FILE])
    subprocess.run(["git", "commit", "-m", "fix(reliability): resolve _save arguments and time import ordering"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("🎉 Done! Check SonarCloud in 3 minutes.")

if __name__ == "__main__":
    main()
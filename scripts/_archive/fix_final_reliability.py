import os
import sys
import re
import py_compile
import shutil
import subprocess

API_FILE = "src/sunnyware/api_keys_store.py"
SAAS_FILE = "src/sunnyware/routes/saas.py"

def apply_fix(filepath, old_str, new_str, description):
    if not os.path.exists(filepath):
        print(f"⚠️ File not found: {filepath}")
        return False
        
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
        
    if old_str not in content:
        print(f"⚠️ Could not find target in {filepath} for: {description}")
        return False
        
    shutil.copy2(filepath, filepath + ".bak")
    content = content.replace(old_str, new_str)
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
        
    try:
        py_compile.compile(filepath, doraise=True)
        os.remove(filepath + ".bak")
        print(f"✅ Fixed: {description} ({filepath})")
        return True
    except Exception as e:
        print(f"❌ Syntax error in {filepath}! Restoring backup.")
        shutil.move(filepath + ".bak", filepath)
        return False

def main():
    print("🚀 Fixing final Reliability issues...\n")

    # 1. Fix saas.py (Ensure import time is at the top)
    if os.path.exists(SAAS_FILE):
        with open(SAAS_FILE, "r", encoding="utf-8") as f:
            saas_content = f.read()
        if not saas_content.startswith("import time"):
            saas_content = "import time\n" + saas_content
            with open(SAAS_FILE, "w", encoding="utf-8") as f:
                f.write(saas_content)
            print("✅ Fixed: Added 'import time' at top of saas.py")

    # 2. Fix api_keys_store.py (Arguments mismatch)
    # We use regex to find _load(anything) and replace with _load()
    if os.path.exists(API_FILE):
        with open(API_FILE, "r", encoding="utf-8") as f:
            api_content = f.read()
        
        # Fix _load(args) -> _load()
        new_api_content = re.sub(r'_load\([^)]*\)', '_load()', api_content)
        
        # Fix _save() -> _save(self.data)
        new_api_content = re.sub(r'_save\(\s*\)', '_save(self.data)', new_api_content)
        
        if new_api_content != api_content:
            with open(API_FILE, "w", encoding="utf-8") as f:
                f.write(new_api_content)
            try:
                py_compile.compile(API_FILE, doraise=True)
                print("✅ Fixed: Corrected _load() and _save() arguments in api_keys_store.py")
            except Exception as e:
                print("❌ Syntax error in api_keys_store.py! Reverting.")
                with open(API_FILE, "w", encoding="utf-8") as f:
                    f.write(api_content)

    print("\n💾 Committing fixes...")
    subprocess.run(["git", "add", "."])
    subprocess.run(["git", "commit", "-m", "fix(reliability): resolve final 4 SonarCloud issues"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("🎉 Done! Check SonarCloud in 3 minutes.")

if __name__ == "__main__":
    main()
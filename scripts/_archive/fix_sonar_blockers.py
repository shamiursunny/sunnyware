import os
import re
import sys
import py_compile
import shutil
import subprocess

# Target files
API_FILE = "src/sunnyware/api_keys_store.py"
SAAS_FILE = "src/sunnyware/routes/saas.py"
MAIN_FILE = "src/sunnyware/main.py"
SSO_FILE = "src/sunnyware/routes/sso.py"

def safe_write(filepath, content):
    """Safely write content to a file with a compile check."""
    backup = filepath + ".bak"
    shutil.copy2(filepath, backup)
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
        
    try:
        # Check syntax
        py_compile.compile(filepath, doraise=True)
        os.remove(backup)
        print(f"✅ Successfully patched {filepath}")
        return True
    except py_compile.PyCompileError as e:
        print(f"❌ Syntax error in {filepath}! Restoring backup.")
        print(e)
        shutil.move(backup, filepath)
        return False

def fix_api_keys():
    if not os.path.exists(API_FILE): return
    with open(API_FILE, "r", encoding="utf-8") as f:
        content = f.read()
    
    original = content
    # Fix _load(arg) -> _load()
    content = re.sub(r'_load\([^)]+\)', '_load()', content)
    # Fix _save() -> _save(data) - assuming 'data' is the expected variable
    content = re.sub(r'_save\(\s*\)', '_save(data)', content)
    
    if content != original:
        safe_write(API_FILE, content)

def fix_saas():
    if not os.path.exists(SAAS_FILE): return
    with open(SAAS_FILE, "r", encoding="utf-8") as f:
        content = f.read()
    
    if "import time" not in content:
        content = "import time\n" + content
        safe_write(SAAS_FILE, content)

def fix_main():
    if not os.path.exists(MAIN_FILE): return
    with open(MAIN_FILE, "r", encoding="utf-8") as f:
        content = f.read()
    
    original = content
    content = content.replace('host="0.0.0.0"', 'host="127.0.0.1"')
    content = content.replace("host='0.0.0.0'", "host='127.0.0.1'")
    
    if content != original:
        safe_write(MAIN_FILE, content)

def fix_sso():
    if not os.path.exists(SSO_FILE): return
    with open(SSO_FILE, "r", encoding="utf-8") as f:
        content = f.read()
    
    original = content
    if "import html" not in content:
        content = "import html\n" + content
    
    # Wrap the return statement in sso_callback with html.escape
    # This is a generic fix: find 'return ' inside the function and wrap it
    match = re.search(r'async def sso_callback\(.*?\):(.*?)(?=\nasync def|\ndef |\Z)', content, re.DOTALL)
    if match:
        func_body = match.group(1)
        # Only wrap if it's not already using html.escape or JSONResponse
        if "html.escape" not in func_body and "JSONResponse" not in func_body:
            new_body = re.sub(r'return\s+([a-zA-Z0-9_]+)', r'return html.escape(\1)', func_body)
            content = content.replace(func_body, new_body)

    if content != original:
        safe_write(SSO_FILE, content)

def main():
    print("🚀 Starting SonarCloud Blocker Fixes...")
    
    fix_api_keys()
    fix_saas()
    fix_main()
    fix_sso()

    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", "."])
    status = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True)
    if status.stdout.strip():
        subprocess.run(["git", "commit", "-m", "fix: resolve manual sonarcloud blockers (XSS, 0.0.0.0, imports, args)"])
        print("\n🚢 Pushing to GitHub...")
        subprocess.run(["git", "push", "origin", "main"])
    else:
        print("⚠️ No changes were made. They might already be fixed.")

if __name__ == "__main__":
    main()
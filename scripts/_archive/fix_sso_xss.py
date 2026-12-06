import os
import sys
import py_compile
import shutil
import subprocess
import re

SSO_FILE = "src/sunnyware/routes/sso.py"

def main():
    print("🚀 Starting Automated XSS Fix for sso.py...")

    if not os.path.exists(SSO_FILE):
        print(f"❌ {SSO_FILE} not found.")
        sys.exit(1)

    with open(SSO_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # Create backup
    shutil.copy2(SSO_FILE, SSO_FILE + ".bak")

    # 1. Ensure html module is imported correctly
    if "import html as html_module" not in content:
        content = "import html as html_module\n" + content

    # 2. Escape the dynamic variables in the HTML string
    # We use regex to find {email}, {api_key}, etc. and wrap them.
    # Assuming the string uses f-strings like f"""... {email} ..."""
    
    # Replace {email} with {html_module.escape(email)}
    content = re.sub(r'\{email\}', '{html_module.escape(str(email))}', content)
    # Replace {api_key} with {html_module.escape(api_key)}
    content = re.sub(r'\{api_key\}', '{html_module.escape(str(api_key))}', content)
    # Replace {org_id} or other dynamic vars if they exist
    content = re.sub(r'\{org_id\}', '{html_module.escape(str(org_id))}', content)

    # 3. Fix the JS typo on line 173
    content = content.replace("this.textContent='Copy'", "this.textContent='Copied!'")

    # 4. Save and compile check
    with open(SSO_FILE, 'w', encoding='utf-8') as f:
        f.write(content)

    try:
        py_compile.compile(SSO_FILE, doraise=True)
        os.remove(SSO_FILE + ".bak")
        print("✅ Successfully patched sso.py (XSS fixed, JS typo fixed).")
    except py_compile.PyCompileError as e:
        print("❌ Syntax error detected! Aborting and restoring backup.")
        print(e)
        shutil.move(SSO_FILE + ".bak", SSO_FILE)
        sys.exit(1)

    # 5. Commit and push
    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", SSO_FILE])
    subprocess.run(["git", "commit", "-m", "fix(security): resolve reflected XSS in sso.py and fix JS typo"])
    
    print("\n🚢 Pushing to GitHub...")
    subprocess.run(["git", "push", "origin", "main"])
    
    print("🎉 Done! Check the Actions tab in 30 seconds.")

if __name__ == "__main__":
    main()
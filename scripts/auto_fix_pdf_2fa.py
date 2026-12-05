import os
import sys
import py_compile
import subprocess
import shutil

TARGET_FILE = "static/admin-v2.html"
BACKUP_FILE = "static/admin-v2.html.tmpbak"

OLD_JS = """    const res = await fetch('/api/saas/invoices/' + encodeURIComponent(invoiceId) + '/pdf', {
      headers: { 'X-API-Key': localStorage.getItem('sunnyware_admin_key') || 'master-admin-key' }
    });
    if (!res.ok) throw new Error('Failed to generate PDF');"""

NEW_JS = """    const apiKey = localStorage.getItem('sunnyware_admin_key') || 'master-admin-key';
    const sess = localStorage.getItem('sunnyware_2fa_session') || '';
    const headers = { 'X-API-Key': apiKey };
    if (sess) headers['X-2FA-Session'] = sess;

    const res = await fetch('/api/saas/invoices/' + encodeURIComponent(invoiceId) + '/pdf', {
      headers: headers
    });
    if (!res.ok) {
      if (res.status === 428) throw new Error('2FA Session Expired. Please refresh the page to verify.');
      throw new Error('Failed to generate PDF');
    }"""

def main():
    print("🚀 Starting Automated PDF 2FA Fix...")
    
    if not os.path.exists(TARGET_FILE):
        print(f"❌ Error: {TARGET_FILE} not found.")
        sys.exit(1)

    # 1. Read the original file
    with open(TARGET_FILE, 'r', encoding='utf-8') as f:
        content = f.read()

    # 2. Check if already applied
    if "if (sess) headers['X-2FA-Session'] = sess;" in content:
        print("✅ 2FA header fix already exists. Skipping injection.")
    else:
        # 3. Create backup
        shutil.copy2(TARGET_FILE, BACKUP_FILE)
        print(f"📦 Created temporary backup: {BACKUP_FILE}")

        # 4. Inject the fix
        if OLD_JS not in content:
            print("❌ Error: Could not find the exact JavaScript block to replace. Aborting.")
            os.remove(BACKUP_FILE)
            sys.exit(1)
            
        new_content = content.replace(OLD_JS, NEW_JS)

        # 5. Save and clean up
        with open(TARGET_FILE, 'w', encoding='utf-8') as f:
            f.write(new_content)
            
        os.remove(BACKUP_FILE)
        print("✨ Successfully injected 2FA header into invoice PDF download function.")

    # 6. Clean Git tree, commit, and deploy
    print("\n💾 Committing fixes...")
    subprocess.run(["git", "add", "."])
    # Check if there are changes to commit
    status = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True)
    if status.stdout.strip():
        subprocess.run(["git", "commit", "-m", "fix(admin): add 2FA session header to invoice PDF download"])
    else:
        print("No changes to commit.")

    print("\n🚢 Triggering deployment pipeline (ship.py)...")
    subprocess.run([sys.executable, "scripts/ship.py"])

if __name__ == "__main__":
    main()
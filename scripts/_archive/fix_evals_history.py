import os
import sys
import py_compile
import subprocess
import shutil

META_FILE = "src/sunnyware/routes/meta.py"
STATUS_FILE = "static/status.html"

def main():
    print("🚀 Starting Automated Evals History Fix...")

    # --- 1. Fix meta.py (Backend) ---
    with open(META_FILE, "r", encoding="utf-8") as f:
        meta_content = f.read()

    if "/api/evals/run-now" not in meta_content:
        shutil.copy2(META_FILE, META_FILE + ".bak")
        
        new_endpoint = '''
@router.post("/api/evals/run-now")
async def evals_run_now():
    """Manually trigger the eval suite to update history."""
    try:
        from ..jobs import evals as _job
        res = await _job.run()
        return {"status": "ok", "result": res}
    except Exception as e:
        return JSONResponse({"error": f"{type(e).__name__}: {e}"}, status_code=500)
'''
        meta_content += new_endpoint
        
        # Compile check
        temp_meta = META_FILE + ".new"
        with open(temp_meta, "w", encoding="utf-8") as f:
            f.write(meta_content)
            
        try:
            py_compile.compile(temp_meta, doraise=True)
            shutil.move(temp_meta, META_FILE)
            os.remove(META_FILE + ".bak")
            print(f"✅ Added POST /api/evals/run-now to {META_FILE}")
        except py_compile.PyCompileError as e:
            print("❌ Syntax error in meta.py! Aborting.")
            print(e)
            os.remove(temp_meta)
            os.remove(META_FILE + ".bak")
            sys.exit(1)
    else:
        print("✅ Backend endpoint already exists.")

    # --- 2. Fix status.html (Frontend) ---
    with open(STATUS_FILE, "r", encoding="utf-8") as f:
        status_content = f.read()

    if "Run Evals Now" not in status_content:
        shutil.copy2(STATUS_FILE, STATUS_FILE + ".bak")
        
        old_func = 'function renderEvals(d){\n  var c = el("div");'
        new_func = '''function renderEvals(d){
  var c = el("div");
  var btn = el("button", "btn small", "Run Evals Now");
  btn.style.marginBottom = "10px";
  btn.onclick = async function() {
    btn.textContent = "Running...";
    btn.disabled = true;
    try {
      const res = await fetch('/api/evals/run-now', {method: 'POST'});
      if (res.ok) { setTimeout(() => location.reload(), 1500); }
      else { btn.textContent = "Failed"; btn.disabled = false; }
    } catch(e) { btn.textContent = "Error"; btn.disabled = false; }
  };
  c.appendChild(btn);'''
        
        if old_func in status_content:
            status_content = status_content.replace(old_func, new_func)
            with open(STATUS_FILE, "w", encoding="utf-8") as f:
                f.write(status_content)
            os.remove(STATUS_FILE + ".bak")
            print(f"✅ Added 'Run Evals Now' button to {STATUS_FILE}")
        else:
            print("❌ Could not find the exact renderEvals block in status.html. Aborting.")
            os.remove(STATUS_FILE + ".bak")
            sys.exit(1)
    else:
        print("✅ Frontend button already exists.")

    # --- 3. Commit and Ship ---
    print("\n💾 Committing changes...")
    subprocess.run(["git", "add", "."])
    subprocess.run(["git", "commit", "-m", "feat(evals): add manual trigger button to status page"])

    print("\n🚢 Triggering deployment pipeline (ship.py)...")
    subprocess.run([sys.executable, "scripts/ship.py"])

if __name__ == "__main__":
    main()
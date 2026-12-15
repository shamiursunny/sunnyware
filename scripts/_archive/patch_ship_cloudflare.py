import os
import sys
import py_compile
import shutil
import subprocess

SHIP_FILE = "scripts/ship.py"

CF_FUNCTION = '''

def run_cloudflare_worker():
    """Deploy the Cloudflare Worker and re-assert custom domain bindings.
    Never fails the ship - only warns if CF is unreachable."""
    import os as _os
    import sys as _sys
    import subprocess as _sp

    if (_os.getenv("SUNNYWARE_SKIP_CF", "") or "").lower() in ("1", "true", "yes"):
        print("  [SKIP] SUNNYWARE_SKIP_CF is set")
        return True

    script = _os.path.join("scripts", "setup_cloudflare_worker.py")
    if not _os.path.exists(script):
        print(f"  [SKIP] {script} not found")
        return True

    print("\\n" + "=" * 70)
    print("  > Cloudflare Worker (calm-block-fa91)")
    print("=" * 70)

    try:
        try:
            _cwd = REPO
        except NameError:
            _cwd = _os.getcwd()

        proc = _sp.run(
            [_sys.executable, script],
            cwd=_cwd,
            capture_output=True,
            text=True,
            timeout=600,
            input="y\\n",
            encoding="utf-8",
            errors="replace",
        )
        tail = (proc.stdout or "").splitlines()[-12:]
        for line in tail:
            print("  " + line)
        if proc.returncode == 0:
            print("  [OK] Worker deployed; custom domains re-bound")
            return True
        else:
            print("  [WARN] Cloudflare deploy returned non-zero (site may still be fine)")
            for line in (proc.stderr or "").splitlines()[-5:]:
                print("  [ERR] " + line)
            return False
    except Exception as e:
        print(f"  [WARN] Cloudflare step skipped: {e}")
        return False

'''

CF_CALL_LINES = [
    "",
    "    # --- Cloudflare Worker + custom domain bindings ---",
    "    run_cloudflare_worker()",
]


def main():
    print("Patching ship.py to add Cloudflare Worker step...")

    if not os.path.exists(SHIP_FILE):
        print(f"ERROR: {SHIP_FILE} not found")
        sys.exit(1)

    with open(SHIP_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    if "run_cloudflare_worker" in content:
        print("ship.py already has the Cloudflare worker step")
        return

    if "def main(" not in content:
        print("Could not find 'def main(' — aborting")
        sys.exit(1)

    # 1. Add the function before main()
    content = content.replace("def main(", CF_FUNCTION + "\n\ndef main(", 1)
    print("Added run_cloudflare_worker() function")

    # 2. Find insertion point for the call
    lines = content.split("\n")
    insertion_idx = None
    anchor_desc = None

    # Preferred: after the last run() that mentions post + security
    for i in range(len(lines) - 1, -1, -1):
        line = lines[i]
        if "run(" in line and "post" in line.lower() and "security" in line.lower():
            insertion_idx = i + 1
            anchor_desc = f"after line {i+1}: {line.strip()[:70]}"
            break

    # Fallback: after the very last run() call
    if insertion_idx is None:
        for i in range(len(lines) - 1, -1, -1):
            if "run(" in lines[i] and "=" in lines[i]:
                insertion_idx = i + 1
                anchor_desc = f"after last run() at line {i+1}"
                break

    if insertion_idx is None:
        print("Could not find insertion point — aborting")
        sys.exit(1)

    print(f"Insertion point: {anchor_desc}")

    new_lines = lines[:insertion_idx] + CF_CALL_LINES + [""] + lines[insertion_idx:]
    content = "\n".join(new_lines)

    # 3. Backup, write, syntax check
    shutil.copy2(SHIP_FILE, SHIP_FILE + ".bak")
    with open(SHIP_FILE, "w", encoding="utf-8") as f:
        f.write(content)

    try:
        py_compile.compile(SHIP_FILE, doraise=True)
        os.remove(SHIP_FILE + ".bak")
        print("Syntax check passed")
    except py_compile.PyCompileError as e:
        print(f"Syntax error — restoring backup\n{e}")
        shutil.move(SHIP_FILE + ".bak", SHIP_FILE)
        sys.exit(1)

    # 4. Self-archive this patch script
    os.makedirs("scripts/_archive", exist_ok=True)
    archive_path = "scripts/_archive/patch_ship_cloudflare.py"
    try:
        os.rename(__file__, archive_path)
        print("Self-archived patch script")
    except Exception:
        archive_path = None

    # 5. Commit both changes together
    print("\nCommitting...")
    subprocess.run(["git", "add", SHIP_FILE])
    if archive_path:
        subprocess.run(["git", "add", archive_path])
    subprocess.run(["git", "commit", "-m", "ci: add Cloudflare Worker deploy step to ship.py"])

    print("\nDone.")
    print("Now run: python scripts/ship.py")


if __name__ == "__main__":
    main()
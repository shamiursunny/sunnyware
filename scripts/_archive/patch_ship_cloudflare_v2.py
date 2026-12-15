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
        for line in (proc.stdout or "").splitlines()[-12:]:
            print("  " + line)
        if proc.returncode == 0:
            print("  [OK] Worker deployed; custom domains re-bound")
            return True
        print("  [WARN] Cloudflare deploy returned non-zero (site may still be fine)")
        for line in (proc.stderr or "").splitlines()[-5:]:
            print("  [ERR] " + line)
        return False
    except Exception as e:
        print(f"  [WARN] Cloudflare step skipped: {e}")
        return False

'''


def find_block_end(lines, start_idx, min_indent=4):
    """Starting after start_idx (inside a block), find the first line at indent <= min_indent
    that is NOT a block-continuation keyword (except/elif/else/finally)."""
    i = start_idx + 1
    while i < len(lines):
        line = lines[i]
        stripped = line.lstrip()
        indent = len(line) - len(stripped)
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        if indent <= min_indent:
            first_word = stripped.split()[0] if stripped.split() else ""
            if first_word not in ("except", "elif", "else", "finally"):
                return i
        i += 1
    return None


def main():
    print("Patching ship.py to add Cloudflare Worker step (v2)...\n")

    if not os.path.exists(SHIP_FILE):
        print(f"ERROR: {SHIP_FILE} not found")
        sys.exit(1)

    with open(SHIP_FILE, "r", encoding="utf-8") as f:
        original = f.read()

    if "run_cloudflare_worker" in original:
        print("ship.py already has the Cloudflare step")
        return

    if "def main(" not in original:
        print("Could not find 'def main(' — aborting")
        sys.exit(1)

    # Add the function before main()
    content = original.replace("def main(", CF_FUNCTION + "\n\ndef main(", 1)
    lines = content.split("\n")

    # Find anchor
    anchor_idx = None
    for i, line in enumerate(lines):
        if 'run("Post-deploy security"' in line:
            anchor_idx = i
            break
    if anchor_idx is None:
        print("Could not find Post-deploy security line — aborting")
        sys.exit(1)

    anchor_line = lines[anchor_idx]
    anchor_indent = len(anchor_line) - len(anchor_line.lstrip())
    print(f"Found anchor at line {anchor_idx+1}, indent={anchor_indent}")
    print(f"  {anchor_line.strip()[:80]}")

    if anchor_indent <= 4:
        insert_idx = anchor_idx + 1
        insert_indent = 4
        print(f"Anchor is at top level — inserting at line {insert_idx+1}")
    else:
        end_idx = find_block_end(lines, anchor_idx, min_indent=4)
        if end_idx is None:
            print("Could not find end of enclosing block — aborting")
            sys.exit(1)
        insert_idx = end_idx
        insert_indent = 4
        print(f"Anchor is inside a nested block — inserting at line {insert_idx+1} (after block ends)")

    indent_str = " " * insert_indent
    insert_lines = [
        "",
        indent_str + "# --- Cloudflare Worker + custom domain bindings ---",
        indent_str + "run_cloudflare_worker()",
        "",
    ]

    new_lines = lines[:insert_idx] + insert_lines + lines[insert_idx:]
    new_content = "\n".join(new_lines)

    # Backup + write + syntax check
    shutil.copy2(SHIP_FILE, SHIP_FILE + ".bak")
    with open(SHIP_FILE, "w", encoding="utf-8") as f:
        f.write(new_content)

    try:
        py_compile.compile(SHIP_FILE, doraise=True)
        os.remove(SHIP_FILE + ".bak")
        print("Syntax check passed")
    except py_compile.PyCompileError as e:
        print(f"Syntax error — restoring backup\n{e}")
        shutil.move(SHIP_FILE + ".bak", SHIP_FILE)
        sys.exit(1)

    # Self-archive this script
    os.makedirs("scripts/_archive", exist_ok=True)
    archive_path = "scripts/_archive/patch_ship_cloudflare_v2.py"
    try:
        os.rename(__file__, archive_path)
        print("Self-archived")
    except Exception:
        archive_path = None

    print("\nCommitting...")
    subprocess.run(["git", "add", SHIP_FILE])
    if archive_path:
        subprocess.run(["git", "add", archive_path])
    subprocess.run(["git", "commit", "-m", "ci: add Cloudflare Worker deploy step to ship.py (v2, correct indent)"])

    print("\nDone. Now run: python scripts/ship.py")


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""Generate CycloneDX-style SBOM from requirements files."""
import json, re, sys
from pathlib import Path
from importlib import metadata

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "compliance" / "sbom.cdx.json"

def version_of(name):
    try:
        return metadata.version(name)
    except Exception:
        return "UNKNOWN"

def license_of(name):
    try:
        md = metadata.metadata(name) or {}
        lic = md.get("License-Expression") or md.get("License") or ""
        lic = lic.splitlines()[0].strip() if lic else ""
        return lic or "NOASSERTION"
    except Exception:
        return "NOASSERTION"

def read_reqs(path):
    pkgs = {}
    if not path.exists():
        return pkgs
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        m = re.match(r"^([A-Za-z0-9_.-]+)(?:==([^;\s]+))?", line)
        if m:
            name = m.group(1)
            ver = m.group(2) or version_of(name)
            pkgs[name] = ver
    return pkgs

def main():
    pkgs = {}
    for req in ("requirements.txt", "requirements-ci.txt"):
        pkgs.update(read_reqs(REPO / req))
    for dist in metadata.distributions():
        name = (dist.metadata.get("Name") or "").strip()
        if name:
            pkgs.setdefault(name, dist.version or "UNKNOWN")

    components = []
    for name, ver in sorted(pkgs.items(), key=lambda x: x[0].lower()):
        purl = f"pkg:pypi/{name}@{ver}"
        components.append({
            "type": "library",
            "bom-ref": purl,
            "name": name,
            "version": ver,
            "purl": purl,
            "licenses": [{"license": {"name": license_of(name)}}],
        })

    try:
        init = (REPO / "src" / "sunnyware" / "__init__.py").read_text(encoding="utf-8")
        m = re.search(r'__version__\s*=\s*["\']([^"\']+)', init)
        ver = m.group(1) if m else "unknown"
    except Exception:
        ver = "unknown"

    bom = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "component": {"type": "application", "name": "sunnyware", "version": ver},
            "tools": [{"vendor": "Sunnyware", "name": "generate_sbom.py"}],
        },
        "components": components,
        "dependencies": [
            {"ref": f"sunnyware@{ver}",
             "dependsOn": [c["bom-ref"] for c in components]}
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(bom, indent=2), encoding="utf-8")
    print(f"SBOM written: {OUT} ({len(components)} components)")

if __name__ == "__main__":
    main()

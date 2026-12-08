#!/usr/bin/env python3
from pathlib import Path
import hashlib, json, re, subprocess, sys, zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "sources"
DIST = ROOT / "dist"
DIST.mkdir(exist_ok=True)
FILES = sorted(SOURCE_DIR.glob("*.js"))
if not FILES:
    raise SystemExit("No source scripts found")

# Conservative static deny-list. Never execute third-party source code here.
DENY = [
    (r"child_process", "Node child_process"),
    (r"\\bexecSync\\s*\\(", "execSync"),
    (r"\\bspawnSync\\s*\\(", "spawnSync"),
    (r"\\bprocess\\s*\\.\\s*exit\\s*\\(", "process.exit"),
    (r"shutdown\\s+/(?:s|r)", "system shutdown command"),
    (r"\\bnew\\s+Function\\s*\\(", "dynamic Function constructor"),
]
manifest = {"name": "Songloft LX Music Sources", "upstream": "pdone/lx-music-source", "sources": []}
for path in FILES:
    content = path.read_text(encoding="utf-8")
    for pattern, label in DENY:
        if re.search(pattern, content, re.IGNORECASE):
            raise SystemExit(f"Blocked {path.name}: matched dangerous pattern: {label}")
    subprocess.run(["node", "--check", str(path)], check=True)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest["sources"].append({"file": path.name, "sha256": digest, "bytes": path.stat().st_size})

manifest_path = DIST / "manifest.json"
manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
zip_path = DIST / "songloft-lx-sources.zip"
with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
    for path in FILES:
        archive.write(path, path.name)
    archive.write(manifest_path, "manifest.json")
    archive.writestr("IMPORT-README.txt", "Songloft LX Music source bundle. Import this ZIP in the LX source manager / custom source importer. Static checks do not guarantee live API availability.\\n")
zip_hash = hashlib.sha256(zip_path.read_bytes()).hexdigest()
(DIST / "SHA256SUMS").write_text(f"{zip_hash}  {zip_path.name}\\n", encoding="utf-8")
print(f"Built {zip_path} ({zip_path.stat().st_size} bytes)")
print(f"Sources: {len(FILES)}")
print(f"SHA256: {zip_hash}")

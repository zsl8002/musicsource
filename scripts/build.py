#!/usr/bin/env python3
from pathlib import Path
import hashlib, json, re, subprocess, zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "sources"
DIST = ROOT / "dist"
DIST.mkdir(exist_ok=True)
FILES = sorted(SOURCE_DIR.glob("*.js"))
if not FILES:
    raise SystemExit("No source scripts found")

# Static-only inspection: third-party scripts are never executed by this builder.
DENY = [
    (r"child_process", "Node child_process"),
    (r"\bexecSync\s*\(", "execSync"),
    (r"\bspawnSync\s*\(", "spawnSync"),
    (r"\bprocess\s*\.\s*exit\s*\(", "process.exit"),
    (r"shutdown\s+/(?:s|r)", "system shutdown command"),
    (r"\bnew\s+Function\s*\(", "dynamic Function constructor"),
]
manifest = {
    "name": "Songloft LX Music Sources",
    "upstream": "pdone/lx-music-source",
    "validation": {
        "javascript_syntax": "node --check",
        "security": "static pattern scan only; source code is not executed",
        "runtime_playback": "not verified by CI"
    },
    "sources": []
}
for path in FILES:
    content = path.read_text(encoding="utf-8")
    for pattern, label in DENY:
        if re.search(pattern, content, re.IGNORECASE):
            raise SystemExit(f"Blocked {path.name}: matched dangerous pattern: {label}")
    subprocess.run(["node", "--check", str(path)], check=True)
    manifest["sources"].append({
        "file": path.name,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "bytes": path.stat().st_size,
        "validation": "syntax_and_static_scan_passed"
    })

audit_json = DIST / "source-audit-report.json"
audit_md = DIST / "source-audit-report.md"
if audit_json.exists():
    audit = json.loads(audit_json.read_text(encoding="utf-8"))
    manifest["candidate_audit"] = audit.get("summary", {})
else:
    manifest["candidate_audit"] = {"status": "not_run"}

manifest_path = DIST / "manifest.json"
manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
zip_path = DIST / "songloft-lx-sources.zip"
with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
    for path in FILES:
        archive.write(path, path.name)
    archive.write(manifest_path, "manifest.json")
    if audit_json.exists():
        archive.write(audit_json, "audit/source-audit-report.json")
    if audit_md.exists():
        archive.write(audit_md, "audit/source-audit-report.md")
    archive.writestr(
        "IMPORT-README.txt",
        "Import individual .js files into Songloft's source manager. "
        "The ZIP is a convenience bundle. CI performs static checks only; "
        "live search and playback are not verified.\n",
    )
zip_hash = hashlib.sha256(zip_path.read_bytes()).hexdigest()
(DIST / "SHA256SUMS").write_text(f"{zip_hash}  {zip_path.name}\n", encoding="utf-8")
print(f"Built {zip_path} ({zip_path.stat().st_size} bytes)")
print(f"Sources: {len(FILES)}")
print(f"SHA256: {zip_hash}")

#!/usr/bin/env python3
"""Discover and statically audit candidate LX Music source repositories.

Untrusted JavaScript is downloaded only for inspection and is NEVER executed.
No candidate is copied into sources/ or the release ZIP automatically.
"""
from __future__ import annotations
import json, os, re, subprocess, tempfile, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
CANDIDATES = json.loads((ROOT / "discovery/lx-hub-repositories.json").read_text())["candidate_repositories"]
DIST = ROOT / "dist"
DIST.mkdir(exist_ok=True)
TOKEN = os.environ.get("GITHUB_TOKEN", "")
MAX_FILES_PER_REPO = 20
MAX_BYTES = 256 * 1024
ALLOWED_LICENSES = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "Unlicense", "CC0-1.0", "MPL-2.0"}
DENY = [
    (r"\bchild_process\b", "child_process"),
    (r"\b(?:exec|execSync|spawn|spawnSync|fork)\s*\(", "process execution"),
    (r"\bprocess\s*\.\s*(?:exit|kill|env)\b", "process control/environment"),
    (r"\b(?:readFileSync|writeFileSync|unlinkSync|rmSync)\s*\(", "filesystem access"),
    (r"\bnew\s+Function\s*\(", "dynamic Function constructor"),
    (r"\beval\s*\(", "eval"),
    (r"(?:api[_-]?key|access[_-]?token|secret|password)\s*[:=]\s*['\"][^'\"]{12,}['\"]", "possible hard-coded credential"),
]
SKIP_PARTS = {".git", "node_modules", "dist", "build", "vendor"}
UA = "musicsource-automated-auditor/1.0"

def request(url: str):
    headers = {"User-Agent": UA, "Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as response:
        data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("file exceeds 256 KiB inspection limit")
        return data

def audit_repo(full_name: str):
    item = {"repository": full_name, "files": [], "errors": []}
    try:
        meta = json.loads(request(f"https://api.github.com/repos/{full_name}"))
        branch = meta.get("default_branch") or "main"
        lic = (meta.get("license") or {}).get("spdx_id") or "NOASSERTION"
        item.update({"default_branch": branch, "license": lic, "html_url": meta.get("html_url")})
        tree = json.loads(request(f"https://api.github.com/repos/{full_name}/git/trees/{quote(branch, safe='')}?recursive=1"))
        if tree.get("truncated"):
            item["errors"].append("Git tree truncated; repository audit incomplete")
        paths = [x["path"] for x in tree.get("tree", []) if x.get("type") == "blob"
                 and x["path"].lower().endswith(".js")
                 and not (set(x["path"].split("/")) & SKIP_PARTS)]
        item["discovered_js_count"] = len(paths)
        for path in paths[:MAX_FILES_PER_REPO]:
            result = {"path": path, "status": "review_required", "findings": []}
            try:
                raw_url = f"https://raw.githubusercontent.com/{full_name}/{quote(branch, safe='')}/{quote(path, safe='/')}"
                content = request(raw_url).decode("utf-8-sig")
                for pattern, label in DENY:
                    if re.search(pattern, content, re.IGNORECASE):
                        result["findings"].append(label)
                with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=True) as tmp:
                    tmp.write(content); tmp.flush()
                    check = subprocess.run(["node", "--check", tmp.name], capture_output=True, text=True, timeout=15)
                if check.returncode:
                    result["findings"].append("JavaScript syntax check failed")
                    result["syntax_error"] = (check.stderr or check.stdout)[-1200:]
                result["bytes"] = len(content.encode("utf-8"))
                result["sha256"] = __import__("hashlib").sha256(content.encode("utf-8")).hexdigest()
                result["static_scan"] = "passed" if not result["findings"] else "flagged"
                if lic not in ALLOWED_LICENSES:
                    result["findings"].append("license not on automatic review allowlist; verify manually")
                result["status"] = "eligible_for_manual_review" if not result["findings"] else "blocked_or_manual_review"
            except Exception as exc:
                result["status"] = "inspection_error"
                result["findings"].append(str(exc)[:300])
            item["files"].append(result)
        item["omitted_due_to_limit"] = max(0, len(paths) - MAX_FILES_PER_REPO)
        item["repository_status"] = "review_required"
    except Exception as exc:
        item["errors"].append(str(exc)[:500])
        item["repository_status"] = "inspection_error"
    return item

results = []
with ThreadPoolExecutor(max_workers=4) as pool:
    futures = {pool.submit(audit_repo, repo): repo for repo in CANDIDATES}
    for future in as_completed(futures):
        results.append(future.result())
results.sort(key=lambda x: x["repository"])
report = {
    "schema_version": 1,
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "policy": {
        "execution": "Never execute candidate JavaScript",
        "promotion": "Discovery results never enter the release bundle automatically",
        "license_allowlist": sorted(ALLOWED_LICENSES),
        "limits": {"max_js_files_per_repo": MAX_FILES_PER_REPO, "max_file_bytes": MAX_BYTES},
        "warning": "Static analysis is not proof of safety or runtime compatibility; manual review and isolated Songloft testing are required."
    },
    "summary": {
        "repositories": len(results),
        "files_inspected": sum(len(x.get("files", [])) for x in results),
        "eligible_for_manual_review": sum(f["status"] == "eligible_for_manual_review" for x in results for f in x.get("files", [])),
        "flagged_or_incomplete": sum(f["status"] != "eligible_for_manual_review" for x in results for f in x.get("files", []))
    },
    "repositories": results
}
(DIST / "source-audit-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
lines = ["# Automated source discovery & audit report", "", f"- Generated: {report['generated_at']}", f"- Repositories: {report['summary']['repositories']}", f"- JS files inspected: {report['summary']['files_inspected']}", f"- Eligible for manual review: {report['summary']['eligible_for_manual_review']}", f"- Flagged/incomplete: {report['summary']['flagged_or_incomplete']}", "", "> Static inspection only. Candidate scripts are never executed or automatically published.", ""]
for repo in results:
    lines += [f"## {repo['repository']}", f"- License: {repo.get('license', 'unknown')}", f"- Status: {repo.get('repository_status')}", f"- Discovered JS: {repo.get('discovered_js_count', 0)}"]
    for f in repo.get("files", []):
        lines.append(f"- `{f['path']}` — **{f['status']}**" + (f"; findings: {', '.join(f['findings'])}" if f.get("findings") else ""))
    for err in repo.get("errors", []): lines.append(f"- Error: {err}")
    lines.append("")
lines += ["## Important limitation", "", "This report does not prove search, song-detail, stream URL, or playback functionality. Runtime tests must be performed in a separately isolated environment with controlled network egress; no third-party script is run by this workflow."]
(DIST / "source-audit-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(json.dumps(report["summary"], ensure_ascii=False))

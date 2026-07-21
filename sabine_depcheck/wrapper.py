"""
Sabine DepCheck — OWASP Dependency Check
=========================================
Wrapper voor OWASP dependency-check CLI.
Auto-downloads op eerste gebruik.

Installatie lokaal: download van https://github.com/dependency-check/DependencyCheck
"""

import subprocess
import shutil
import zipfile
import os
from pathlib import Path
from typing import Optional

_TOOL_DIR = Path.home() / ".sabine" / "tools" / "depcheck"
_DEPCHECK = _TOOL_DIR / "dependency-check" / "bin" / "dependency-check.bat"


def _ensure_installed() -> None:
    if _DEPCHECK.exists():
        return
    _TOOL_DIR.mkdir(parents=True, exist_ok=True)
    
    import urllib.request, tempfile
    url = "https://github.com/dependency-check/DependencyCheck/releases/download/v12.1.0/dependency-check-12.1.0-release.zip"
    print(f"[sabine-depcheck] Downloading {url}...")
    
    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tmp:
        urllib.request.urlretrieve(url, tmp.name)
        with zipfile.ZipFile(tmp.name, 'r') as zf:
            zf.extractall(_TOOL_DIR)
        os.unlink(tmp.name)


def scan(project_path: str, output_format: str = "JSON") -> dict:
    """Scan project dependencies for known CVEs.
    
    Args:
        project_path: Path to project directory
        output_format: JSON, HTML, CSV, or ALL
    
    Returns:
        {"success": bool, "dependencies": int, "vulnerabilities": int}
    """
    if not _DEPCHECK.exists():
        return {"success": False, "error": "Dependency-Check not installed. Install via Sabine Core dependency manager.",
                "error_code": "DEPENDENCY_REQUIRED"}
    
    out_dir = Path(project_path) / "depcheck-report"
    out_dir.mkdir(exist_ok=True)
    
    # dependency-check uses .bat on Windows
    cmd = [
        str(_DEPCHECK),
        "--project", Path(project_path).name,
        "--scan", project_path,
        "--format", output_format,
        "--out", str(out_dir),
    ]
    
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    
    # Parse JSON output
    json_file = out_dir / "dependency-check-report.json"
    if json_file.exists():
        import json
        with open(json_file) as f:
            data = json.load(f)
        deps = len(data.get("dependencies", []))
        vulns = sum(len(d.get("vulnerabilities", [])) for d in data.get("dependencies", []))
        return {"success": True, "dependencies": deps, "vulnerabilities": vulns}
    
    return {"success": r.returncode == 0, "output": r.stdout[-500:]}


def version() -> str:
    return "12.1.0"

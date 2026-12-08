"""Write reproducible manifests next to evaluation result files."""

from __future__ import annotations

import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any


EVALUATION_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = EVALUATION_ROOT.parent
PYTHON_ENV = PROJECT_ROOT / "Travel_python" / "travel_ai_python" / ".env"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _git(*args: str) -> str:
    try:
        return subprocess.check_output(
            ["git", *args],
            cwd=PROJECT_ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return ""


def _read_env_value(path: Path, key: str) -> str:
    if not path.exists():
        return ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith(f"{key}="):
            return line.split("=", 1)[1].strip()
    return ""


def write_manifest(
    output: Path,
    *,
    run_id: str,
    dataset: Path,
    query_count: int,
    group: str | None,
    query_id: str | None,
    repeat: int,
    concurrency: int,
    timeout: float,
    base_url: str,
    retries: int = 0,
) -> Path:
    project_root = PROJECT_ROOT.resolve()
    dataset_path = dataset.resolve()
    output_path = output.resolve()
    manifest = {
        "schema_version": 1,
        "run_id": run_id,
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "base_commit": _git("rev-parse", "HEAD"),
        "working_tree_dirty": bool(_git("status", "--porcelain")),
        "endpoint": f"{base_url.rstrip('/')}/api/chat",
        "model": _read_env_value(PYTHON_ENV, "AI_MODEL_NAME"),
        "dataset": {
            "path": str(dataset_path.relative_to(project_root)),
            "sha256": sha256_file(dataset_path),
            "group": group,
            "query_id": query_id,
            "query_count": query_count,
            "repeat": repeat,
            "concurrency": concurrency,
            "timeout_seconds": timeout,
            "retries": retries,
        },
        "artifacts": {
            "raw_results": str(output_path.relative_to(project_root)),
        },
    }
    manifest_path = output_path.with_name(f"{output_path.stem}_manifest.json")
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return manifest_path

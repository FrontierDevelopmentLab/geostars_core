"""Host-UID-aligned atomic file and JSONL persistence helpers for containerized runs."""

from __future__ import annotations

import contextlib
import json
import os
import tempfile
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

from geostars_core.benchmark.models import StageTiming


def _detect_host_uid_gid(path: Path) -> tuple[int, int] | None:
    if os.geteuid() != 0:
        return None
    for candidate in (path, *path.parents):
        if candidate.exists():
            st = candidate.stat()
            if st.st_uid != 0 or st.st_gid != 0:
                return (st.st_uid, st.st_gid)
    return None


def _align_owner(path: Path, owner: tuple[int, int] | None) -> None:
    if owner is None or os.geteuid() != 0:
        return
    with contextlib.suppress(OSError):
        os.chown(path, owner[0], owner[1])


def ensure_host_writable_dir(directory: Path) -> Path:
    """Create ``directory`` (and missing parents) owned by the host bind-mount UID/GID."""
    owner = _detect_host_uid_gid(directory)
    missing: list[Path] = []
    cur = directory
    while not cur.exists():
        missing.append(cur)
        if cur.parent == cur:
            break
        cur = cur.parent
    directory.mkdir(parents=True, exist_ok=True)
    for created in reversed(missing):
        with contextlib.suppress(OSError):
            os.chmod(created, 0o755)
        _align_owner(created, owner)
    return directory


def atomic_write_text(path: Path, content: str, *, mode: int = 0o644) -> Path:
    """Atomically write UTF-8 text to ``path`` with ``0o644`` host-readable permissions."""
    ensure_host_writable_dir(path.parent)
    owner = _detect_host_uid_gid(path.parent)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.chmod(tmp_path, mode)
        _align_owner(tmp_path, owner)
        os.replace(tmp_path, path)
    except Exception:
        with contextlib.suppress(OSError):
            tmp_path.unlink()
        raise
    return path


def atomic_write_json(path: Path, payload: Any) -> Path:
    """Atomically write pretty-printed JSON to ``path``."""
    return atomic_write_text(path, json.dumps(payload, indent=2, ensure_ascii=False) + "\n")


def append_jsonl(path: Path, record: dict[str, Any]) -> None:
    """Append a single JSON object line to ``path``, ensuring host ownership."""
    ensure_host_writable_dir(path.parent)
    owner = _detect_host_uid_gid(path.parent)
    existed = path.exists()
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    if not existed:
        with contextlib.suppress(OSError):
            os.chmod(path, 0o644)
        _align_owner(path, owner)


def write_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> Path:
    """Atomically write an iterable of JSON objects as JSONL."""
    lines = [json.dumps(rec, ensure_ascii=False) for rec in records]
    return atomic_write_text(path, ("\n".join(lines) + "\n") if lines else "")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Read a JSONL file (or JSON array fallback) into a list of dicts."""
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return []
    if text.startswith("["):
        loaded = json.loads(text)
        return (
            [item for item in loaded if isinstance(item, dict)] if isinstance(loaded, list) else []
        )
    records: list[dict[str, Any]] = []
    for line in text.splitlines():
        cleaned = line.strip()
        if not cleaned:
            continue
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            records.append(parsed)
    return records


def load_responses_from_paths(
    run_paths: Sequence[str | Path],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Load response dicts and snapshot dicts from one or more run directories or JSONL files."""
    responses: list[dict[str, Any]] = []
    snapshots: list[dict[str, Any]] = []
    for raw in run_paths:
        p = Path(raw)
        if p.is_dir():
            resp_file = p / "responses.jsonl"
            if resp_file.exists():
                responses.extend(read_jsonl(resp_file))
            snap_file = p / "snapshots.json"
            if snap_file.exists():
                loaded = json.loads(snap_file.read_text(encoding="utf-8"))
                if isinstance(loaded, list):
                    snapshots.extend(x for x in loaded if isinstance(x, dict))
                elif isinstance(loaded, dict):
                    snapshots.append(loaded)
        elif p.is_file():
            responses.extend(read_jsonl(p))
            sibling = p.parent / "snapshots.json"
            if sibling.exists():
                loaded = json.loads(sibling.read_text(encoding="utf-8"))
                if isinstance(loaded, list):
                    snapshots.extend(x for x in loaded if isinstance(x, dict))
    return responses, snapshots


def append_stage_timing(path: Path, timing: StageTiming) -> StageTiming:
    """Append a validated ``StageTiming`` entry to a JSONL timing log."""
    append_jsonl(path, timing.model_dump(mode="json"))
    return timing


def load_stage_timings_from_paths(paths: Sequence[str | Path]) -> list[StageTiming]:
    """Load ``StageTiming`` records from JSONL/JSON files or dirs containing ``timings.jsonl``."""
    timings: list[StageTiming] = []
    seen_files: set[Path] = set()
    for raw in paths:
        p = Path(raw)
        target = (p / "timings.jsonl") if p.is_dir() else p
        if not target.is_file():
            continue
        resolved = target.resolve()
        if resolved in seen_files:
            continue
        seen_files.add(resolved)
        text = target.read_text(encoding="utf-8").strip()
        if not text:
            continue
        if text.startswith("{") and "\n" not in text:
            parsed = json.loads(text)
            if isinstance(parsed, dict) and isinstance(parsed.get("stage_timings"), list):
                for item in parsed["stage_timings"]:
                    if isinstance(item, dict):
                        timings.append(StageTiming.model_validate(item))
                continue
        if text.startswith("{"):
            try:
                parsed_obj = json.loads(text)
            except json.JSONDecodeError:
                parsed_obj = None
            if isinstance(parsed_obj, dict) and isinstance(parsed_obj.get("stage_timings"), list):
                for item in parsed_obj["stage_timings"]:
                    if isinstance(item, dict):
                        timings.append(StageTiming.model_validate(item))
                continue
        for rec in read_jsonl(target):
            if "stage" in rec and "duration_s" in rec:
                timings.append(StageTiming.model_validate(rec))
    return timings

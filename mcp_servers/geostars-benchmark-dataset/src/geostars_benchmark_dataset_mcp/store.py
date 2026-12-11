"""In-memory cached dataset index and path resolution for ``geostars-benchmark-dataset``."""

from __future__ import annotations

import os
import threading
import time
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from geostars_core.benchmark.dataset import load_eoqa_dataset
from geostars_core.benchmark.models import BenchmarkQuestion

_CONTAINER_WORKSPACE_DATASET = Path("/workspace/data/eoqa_benchmark.json")
_CONTAINER_BAKED_DATASET = Path("/app/data/eoqa_benchmark.json")


@dataclass(frozen=True)
class DatasetIndex:
    """Cached, immutable view of a loaded benchmark JSON dataset."""

    path: Path
    mtime_ns: int
    size: int
    questions: tuple[BenchmarkQuestion, ...]
    by_id: dict[str, BenchmarkQuestion]
    load_duration_s: float


def resolve_dataset_path(
    dataset_path: str | Path | None = None,
    *,
    env: Mapping[str, str] | None = None,
) -> Path:
    """Resolve the EOQA benchmark JSON file path in deterministic precedence order.

    1. Explicit ``dataset_path`` argument.
    2. ``GEOSTARS_BENCHMARK_DATASET`` environment variable.
    3. ``GEOSTARS_BENCHMARK_DATASET_FILE`` environment variable (e.g. secret/file mount).
    4. ``/workspace/data/eoqa_benchmark.json`` (when host workspace is mounted).
    5. ``GEOSTARS_BENCHMARK_DEFAULT_DATASET`` env var or ``/app/data/eoqa_benchmark.json``.
    6. Repository-relative ``data/eoqa_benchmark.json`` (for local non-container runs/tests).
    """
    environ = env if env is not None else os.environ

    if dataset_path is not None and str(dataset_path).strip():
        explicit = Path(str(dataset_path).strip()).expanduser()
        if not explicit.is_file():
            raise FileNotFoundError(f"Benchmark dataset file not found at '{explicit}'.")
        return explicit.resolve()

    candidates: list[Path] = []
    for var in (
        "GEOSTARS_BENCHMARK_DATASET",
        "GEOSTARS_BENCHMARK_DATASET_FILE",
    ):
        raw = environ.get(var, "").strip()
        if raw:
            candidates.append(Path(raw).expanduser())

    candidates.append(_CONTAINER_WORKSPACE_DATASET)

    default_env = environ.get("GEOSTARS_BENCHMARK_DEFAULT_DATASET", "").strip()
    if default_env:
        candidates.append(Path(default_env).expanduser())
    candidates.append(_CONTAINER_BAKED_DATASET)

    # Local repository fallback (mcp_servers/geostars-benchmark-dataset/src/<pkg>/store.py)
    file_parents = Path(__file__).resolve().parents
    if len(file_parents) > 4:
        candidates.append(file_parents[4] / "data" / "eoqa_benchmark.json")

    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()

    searched = ", ".join(str(c) for c in candidates)
    raise FileNotFoundError(
        "Could not locate eoqa_benchmark.json. Provide dataset_path or set "
        f"GEOSTARS_BENCHMARK_DATASET. Searched: {searched}"
    )


class DatasetStore:
    """Thread-safe in-memory cache of loaded ``DatasetIndex`` objects keyed by path and mtime."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._cache: dict[Path, DatasetIndex] = {}

    def get(
        self,
        dataset_path: str | Path | None = None,
        *,
        env: Mapping[str, str] | None = None,
    ) -> tuple[DatasetIndex, bool]:
        """Return ``(DatasetIndex, cache_hit)`` for the resolved dataset path."""
        resolved = resolve_dataset_path(dataset_path, env=env)
        st = resolved.stat()
        with self._lock:
            cached = self._cache.get(resolved)
            if (
                cached is not None
                and cached.mtime_ns == st.st_mtime_ns
                and cached.size == st.st_size
            ):
                return (cached, True)

        t0 = time.perf_counter()
        loaded = load_eoqa_dataset(resolved)
        elapsed_s = round(time.perf_counter() - t0, 4)
        index = DatasetIndex(
            path=resolved,
            mtime_ns=st.st_mtime_ns,
            size=st.st_size,
            questions=tuple(loaded),
            by_id={q.id: q for q in loaded},
            load_duration_s=elapsed_s,
        )
        with self._lock:
            self._cache[resolved] = index
        return (index, False)

    def clear(self) -> None:
        """Clear all cached dataset indexes."""
        with self._lock:
            self._cache.clear()


DEFAULT_STORE = DatasetStore()

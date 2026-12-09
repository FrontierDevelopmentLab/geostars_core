"""Headless Docker-safe Google Earth Engine authentication and BackendProvider."""

from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from geostars_core.pipelines.context import ExecutionContext

logger = logging.getLogger(__name__)

_INITIALIZED_PROJECT: str | None = None


@dataclass(frozen=True)
class GEEAuthConfig:
    """Optional explicit configuration for Google Earth Engine initialization."""

    project: str | None = None
    key_path: Path | None = None
    service_account: str | None = None


def reset_gee_init_state() -> None:
    """Reset module-level initialization cache (primarily for unit tests)."""
    global _INITIALIZED_PROJECT
    _INITIALIZED_PROJECT = None


def initialize_gee(
    config: GEEAuthConfig | None = None,
    *,
    force: bool = False,
    ee_module: Any | None = None,
) -> str:
    """Initialize Google Earth Engine using a 3-level headless fallback chain.

    1. Explicit ``config.key_path`` service-account JSON key file.
    2. Environment service-account key file (``GEE_PRIVATE_KEY_PATH`` or
       ``GOOGLE_APPLICATION_CREDENTIALS``), with optional ``GEE_SERVICE_ACCOUNT``
       / ``EE_SERVICE_ACCOUNT`` (falling back to ``client_email`` in the JSON).
    3. Default user credentials (for example mounted ``~/.config/earthengine``)
       paired with ``GEE_PROJECT`` or ``EARTHENGINE_PROJECT``.
    """
    global _INITIALIZED_PROJECT
    if _INITIALIZED_PROJECT is not None and not force:
        return _INITIALIZED_PROJECT

    ee = ee_module
    if ee is None:
        import ee as _ee

        ee = _ee

    cfg = config or GEEAuthConfig()
    env_project = cfg.project or os.getenv("GEE_PROJECT") or os.getenv("EARTHENGINE_PROJECT")
    env_sa = (
        cfg.service_account
        or os.getenv("GEE_SERVICE_ACCOUNT")
        or os.getenv("EE_SERVICE_ACCOUNT")
    )

    # Level 1: explicit service-account key path
    if cfg.key_path is not None:
        project = _init_with_key_file(ee, cfg.key_path, env_sa, env_project)
        _INITIALIZED_PROJECT = project
        return project

    # Level 2: environment service-account key file
    env_key_raw = os.getenv("GEE_PRIVATE_KEY_PATH") or os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if env_key_raw:
        env_key_path = Path(env_key_raw).expanduser()
        if env_key_path.is_file():
            try:
                project = _init_with_key_file(ee, env_key_path, env_sa, env_project)
                _INITIALIZED_PROJECT = project
                return project
            except Exception as exc:
                logger.warning("GEE service-account key initialization failed: %s", exc)
        else:
            logger.warning("Configured GEE key path does not exist: %s", env_key_path)

    # Level 3: default user credentials (~/.config/earthengine)
    if not env_project:
        raise RuntimeError(
            "Google Earth Engine project ID is required. Set GEE_PROJECT or "
            "EARTHENGINE_PROJECT (or provide a service-account JSON key with project_id)."
        )

    try:
        ee.Initialize(project=env_project)
    except Exception as exc:
        raise RuntimeError(
            "Failed to initialize Google Earth Engine with default credentials for project "
            f"'{env_project}'. Authenticate on the host (`earthengine authenticate`) so "
            "~/.config/earthengine is mounted, or provide GOOGLE_APPLICATION_CREDENTIALS / "
            f"GEE_PRIVATE_KEY_PATH. Error: {exc}"
        ) from exc

    logger.debug("Initialized GEE using default credentials for project=%s", env_project)
    _INITIALIZED_PROJECT = env_project
    return env_project


def _init_with_key_file(
    ee: Any,
    key_path: Path,
    explicit_sa: str | None,
    explicit_project: str | None,
) -> str:
    if not key_path.is_file():
        raise FileNotFoundError(f"GEE service-account key file not found: {key_path}")
    key_data = json.loads(key_path.read_text(encoding="utf-8"))
    sa_email = explicit_sa or key_data.get("client_email")
    project = explicit_project or key_data.get("project_id")
    if not sa_email:
        raise ValueError(
            f"Service account email not found in '{key_path}' or GEE_SERVICE_ACCOUNT."
        )
    if not project:
        raise ValueError(
            f"GEE project ID not found in '{key_path}' or GEE_PROJECT / EARTHENGINE_PROJECT."
        )
    credentials = ee.ServiceAccountCredentials(sa_email, str(key_path))
    ee.Initialize(credentials, project=project)
    logger.debug("Initialized GEE using service account %s for project=%s", sa_email, project)
    return str(project)


class GEEBackendProvider:
    """``geostars_core.pipelines.BackendProvider`` managing Earth Engine initialization."""

    def __init__(
        self,
        config: GEEAuthConfig | None = None,
        *,
        ee_module: Any | None = None,
    ) -> None:
        self._config = config
        self._ee_module = ee_module

    def setup(self, context: ExecutionContext) -> None:
        project = initialize_gee(self._config, ee_module=self._ee_module)
        ee = self._ee_module
        if ee is None:
            import ee as _ee

            ee = _ee
        context.set_resource("ee", ee)
        context.set_resource("gee_project", project)

    def teardown(self, context: ExecutionContext) -> None:
        return None

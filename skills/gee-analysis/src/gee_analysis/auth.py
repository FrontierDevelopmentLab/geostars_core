"""Headless Docker-safe Google Earth Engine authentication and BackendProvider."""

from __future__ import annotations

import contextlib
import importlib
import json
import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from geostars_core.pipelines.context import ExecutionContext

logger = logging.getLogger(__name__)

_INITIALIZED_PROJECT: str | None = None
_GEE_SCOPES: tuple[str, ...] = (
    "https://www.googleapis.com/auth/earthengine",
    "https://www.googleapis.com/auth/cloud-platform",
)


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

    1. Explicit ``config.key_path`` credential JSON file (supports both
       ``service_account`` keys and ``authorized_user`` ADC files).
    2. Environment credential JSON file (``GEE_PRIVATE_KEY_PATH`` or
       ``GOOGLE_APPLICATION_CREDENTIALS``), supporting both ``service_account``
       keys and ``authorized_user`` ADC files.
    3. Mounted default user credentials (``~/.config/earthengine`` or
       ``~/.config/gcloud`` ADC), resolving project in the same order as
       ``earthengine-api``: ``GEE_PROJECT`` / ``EARTHENGINE_PROJECT`` ->
       ``~/.config/earthengine/credentials`` (``project``) ->
       ``~/.config/gcloud/application_default_credentials.json``
       (``quota_project_id``).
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

    # Level 1: explicit credential file path
    if cfg.key_path is not None:
        project = _init_with_key_file(
            ee,
            cfg.key_path,
            env_sa,
            env_project,
            use_default_adc=(ee_module is not None),
        )
        _INITIALIZED_PROJECT = project
        return project

    # Level 2: environment credential file path
    env_key_raw = os.getenv("GEE_PRIVATE_KEY_PATH") or os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    if env_key_raw:
        env_key_path = Path(env_key_raw).expanduser()
        if env_key_path.is_file():
            try:
                project = _init_with_key_file(
                    ee,
                    env_key_path,
                    env_sa,
                    env_project,
                    use_default_adc=(ee_module is not None),
                )
                _INITIALIZED_PROJECT = project
                return project
            except Exception as exc:
                logger.warning("GEE credential file initialization failed: %s", exc)
        else:
            logger.warning("Configured GEE credential path does not exist: %s", env_key_path)

    # Level 2.5: persistent global service account file (~/.config/earthengine/service_account.json)
    persistent_sa_path = Path.home() / ".config" / "earthengine" / "service_account.json"
    if persistent_sa_path.is_file():
        try:
            project = _init_with_key_file(
                ee,
                persistent_sa_path,
                env_sa,
                env_project,
                use_default_adc=(ee_module is not None),
            )
            _INITIALIZED_PROJECT = project
            return project
        except Exception as exc:
            logger.warning("Persistent GEE service account initialization failed: %s", exc)

    # Level 3: default user credentials (~/.config/earthengine or ~/.config/gcloud ADC)
    resolved_project = (
        env_project
        or _read_earthengine_credentials_project()
        or _read_default_adc_quota_project()
    )
    if not resolved_project:
        raise RuntimeError(
            "Google Earth Engine project ID is required. Set GEE_PROJECT or "
            "EARTHENGINE_PROJECT, configure ~/.config/earthengine/credentials "
            "(`earthengine set_project`), or provide a service-account / gcloud ADC JSON "
            "with a project ID."
        )

    try:
        ee.Initialize(project=resolved_project)
    except Exception as exc:
        raise RuntimeError(
            "Failed to initialize Google Earth Engine with default credentials for project "
            f"'{resolved_project}'. Authenticate on the host (`earthengine authenticate` or "
            "`gcloud auth application-default login`) so ~/.config/earthengine or "
            "~/.config/gcloud is mounted, or provide GOOGLE_APPLICATION_CREDENTIALS / "
            f"GEE_PRIVATE_KEY_PATH. Error: {exc}"
        ) from exc

    logger.debug("Initialized GEE using default credentials for project=%s", resolved_project)
    _INITIALIZED_PROJECT = resolved_project
    return resolved_project


def _read_earthengine_credentials_project() -> str | None:
    """Read ``project`` from persistent Earth Engine credentials if present on disk."""
    ee_cred_path = Path.home() / ".config" / "earthengine" / "credentials"
    if not ee_cred_path.is_file():
        return None
    with contextlib.suppress(Exception):
        data = json.loads(ee_cred_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            for key in ("project", "quota_project_id", "project_id"):
                raw_proj = data.get(key)
                if isinstance(raw_proj, (str, int)) and not isinstance(raw_proj, bool):
                    project = str(raw_proj).strip()
                    if project:
                        return project
    return None


def _read_default_adc_quota_project() -> str | None:
    """Read ``quota_project_id`` from default gcloud ADC if present on disk."""
    adc_path = Path.home() / ".config" / "gcloud" / "application_default_credentials.json"
    if not adc_path.is_file():
        return None
    with contextlib.suppress(Exception):
        data = json.loads(adc_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            raw_qp = data.get("quota_project_id")
            if isinstance(raw_qp, (str, int)) and not isinstance(raw_qp, bool):
                quota_project = str(raw_qp).strip()
                if quota_project:
                    return quota_project
    return None


def _init_with_key_file(
    ee: Any,
    key_path: Path,
    explicit_sa: str | None,
    explicit_project: str | None,
    *,
    use_default_adc: bool = False,
) -> str:
    if not key_path.is_file():
        raise FileNotFoundError(f"GEE credential file not found: {key_path}")
    key_data = json.loads(key_path.read_text(encoding="utf-8"))
    cred_type = key_data.get("type")

    if cred_type == "authorized_user":
        project = explicit_project or key_data.get("quota_project_id")
        if not project:
            raise ValueError(
                f"GEE project ID not found in authorized_user ADC file '{key_path}' "
                "(quota_project_id) or GEE_PROJECT / EARTHENGINE_PROJECT."
            )
        if use_default_adc:
            ee.Initialize(project=project)
        else:
            google_auth: Any = importlib.import_module("google.auth")
            credentials, _ = google_auth.load_credentials_from_file(
                str(key_path), scopes=_GEE_SCOPES
            )
            ee.Initialize(credentials, project=project)
        logger.debug("Initialized GEE using authorized_user ADC for project=%s", project)
        return str(project)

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

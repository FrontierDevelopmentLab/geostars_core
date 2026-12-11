"""Headless Google Earth Engine STAC metadata and availability helpers."""

from __future__ import annotations

import contextlib
import importlib
import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

STAC_BASE_URL = "https://earthengine-stac.storage.googleapis.com/catalog"
_GEE_SCOPES: tuple[str, ...] = (
    "https://www.googleapis.com/auth/earthengine",
    "https://www.googleapis.com/auth/cloud-platform",
)
_INITIALIZED_PROJECT: str | None = None
_STAC_CACHE: dict[str, dict[str, Any]] = {}


def fetch_gee_stac_metadata(dataset_id: str, *, timeout: int = 20) -> dict[str, Any]:
    """Fetch official GEE STAC JSON metadata for ``dataset_id``."""
    catalog_id = dataset_id.strip().replace("/", "_")
    if catalog_id in _STAC_CACHE:
        return _STAC_CACHE[catalog_id]

    provider = catalog_id.split("_", maxsplit=1)[0]
    url = f"{STAC_BASE_URL}/{provider}/{catalog_id}.json"

    import requests

    response = requests.get(url, timeout=timeout)
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError(f"Unexpected STAC response format for '{dataset_id}'.")
    _STAC_CACHE[catalog_id] = payload
    return payload


def extract_band_names_from_stac(meta: dict[str, Any]) -> set[str]:
    """Extract declared band names from either raw GEE STAC JSON or simplified metadata dicts."""
    names: set[str] = set()

    def _consume(raw_bands: Any) -> None:
        if not isinstance(raw_bands, list):
            return
        for band in raw_bands:
            if isinstance(band, dict):
                bname = band.get("name") or band.get("id")
                if isinstance(bname, str) and bname.strip():
                    names.add(bname.strip())
            elif isinstance(band, str) and band.strip():
                names.add(band.strip())

    _consume(meta.get("bands"))
    summaries = meta.get("summaries")
    if isinstance(summaries, dict):
        _consume(summaries.get("eo:bands"))
        _consume(summaries.get("bands"))
    return names


def reset_gee_init_state() -> None:
    """Reset module-level initialization cache (primarily for unit tests)."""
    global _INITIALIZED_PROJECT
    _INITIALIZED_PROJECT = None


def initialize_gee_headless(*, ee_module: Any | None = None) -> str:
    """Initialize Earth Engine headlessly (service account, authorized_user ADC, or default).

    Project precedence for default credentials matches ``earthengine-api``:
    1. Explicit ``GEE_PROJECT`` / ``EARTHENGINE_PROJECT`` environment variables.
    2. ``project`` stored in ``~/.config/earthengine/credentials`` (matching the
       persistent Earth Engine OAuth credentials loaded first by ``ee.Initialize``).
    3. ``quota_project_id`` stored in ``~/.config/gcloud/application_default_credentials.json``.
    """
    global _INITIALIZED_PROJECT
    if _INITIALIZED_PROJECT is not None and ee_module is None:
        return _INITIALIZED_PROJECT

    ee = ee_module if ee_module is not None else importlib.import_module("ee")
    env_project = os.getenv("GEE_PROJECT") or os.getenv("EARTHENGINE_PROJECT")
    env_sa = os.getenv("GEE_SERVICE_ACCOUNT") or os.getenv("EE_SERVICE_ACCOUNT")
    env_key_raw = os.getenv("GEE_PRIVATE_KEY_PATH") or os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

    if env_key_raw:
        key_path = Path(env_key_raw).expanduser()
        if key_path.is_file():
            key_data = json.loads(key_path.read_text(encoding="utf-8"))
            cred_type = key_data.get("type")
            if cred_type == "authorized_user":
                project = env_project or key_data.get("quota_project_id")
                if not project:
                    raise RuntimeError(
                        "GEE project ID not found in authorized_user ADC or GEE_PROJECT."
                    )
                if ee_module is not None:
                    ee.Initialize(project=str(project))
                else:
                    google_auth: Any = importlib.import_module("google.auth")
                    creds, _ = google_auth.load_credentials_from_file(
                        str(key_path), scopes=_GEE_SCOPES
                    )
                    ee.Initialize(creds, project=str(project))
                if ee_module is None:
                    _INITIALIZED_PROJECT = str(project)
                return str(project)

            sa_email = env_sa or key_data.get("client_email")
            project = env_project or key_data.get("project_id")
            if sa_email and project:
                creds = ee.ServiceAccountCredentials(sa_email, str(key_path))
                ee.Initialize(creds, project=str(project))
                if ee_module is None:
                    _INITIALIZED_PROJECT = str(project)
                return str(project)

    # Level 2.5: persistent global service account file (~/.config/earthengine/service_account.json)
    persistent_sa_path = Path.home() / ".config" / "earthengine" / "service_account.json"
    if persistent_sa_path.is_file():
        key_data = json.loads(persistent_sa_path.read_text(encoding="utf-8"))
        sa_email = env_sa or key_data.get("client_email")
        project = env_project or key_data.get("project_id")
        if sa_email and project:
            creds = ee.ServiceAccountCredentials(sa_email, str(persistent_sa_path))
            ee.Initialize(creds, project=str(project))
            if ee_module is None:
                _INITIALIZED_PROJECT = str(project)
            return str(project)

    resolved_project = (
        env_project
        or _read_earthengine_credentials_project()
        or _read_default_adc_quota_project()
    )
    if not resolved_project:
        raise RuntimeError(
            "GEE project ID not configured (set GEE_PROJECT / EARTHENGINE_PROJECT, "
            "run `earthengine set_project`, or mount gcloud ADC with quota_project_id)."
        )
    ee.Initialize(project=resolved_project)
    if ee_module is None:
        _INITIALIZED_PROJECT = resolved_project
    return resolved_project


def check_gee_imagery_availability(
    dataset_id: str,
    start_date: str,
    end_date: str,
    *,
    aoi: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Query Earth Engine for image availability over a date range and optional AOI."""
    initialize_gee_headless()
    ee: Any = importlib.import_module("ee")
    collection = ee.ImageCollection(dataset_id).filterDate(start_date, end_date)
    if aoi and "north_west" in aoi and "south_east" in aoi:
        nw = aoi["north_west"]
        se = aoi["south_east"]
        if isinstance(nw, list) and isinstance(se, list) and len(nw) == 2 and len(se) == 2:
            rect = ee.Geometry.Rectangle([float(nw[0]), float(se[1]), float(se[0]), float(nw[1])])
            collection = collection.filterBounds(rect)
    count = int(collection.size().getInfo())
    return {
        "dataset_id": dataset_id,
        "start_date": start_date,
        "end_date": end_date,
        "image_count": count,
    }


def _read_earthengine_credentials_project() -> str | None:
    """Read ``project`` from persistent Earth Engine credentials if present on disk."""
    ee_cred_path = Path.home() / ".config" / "earthengine" / "credentials"
    if not ee_cred_path.is_file():
        return None
    with contextlib.suppress(Exception):
        data = json.loads(ee_cred_path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            for key in ("project", "quota_project_id", "project_id"):
                raw = data.get(key)
                if isinstance(raw, (str, int)) and not isinstance(raw, bool):
                    project = str(raw).strip()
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
            raw = data.get("quota_project_id")
            if isinstance(raw, (str, int)) and not isinstance(raw, bool):
                quota_project = str(raw).strip()
                if quota_project:
                    return quota_project
    return None

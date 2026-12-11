"""Configuration and credential resolution for the ``geostars-eve`` MCP server."""

from __future__ import annotations

import contextlib
import json
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_EVE_BASE_URL = "https://eve-chat.chat/api"
DEFAULT_PUBLIC_COLLECTIONS: tuple[str, ...] = (
    "ESA EO Knowledge Base",
    "EVE open access",
)
DEFAULT_RAG_MCP_SERVERS: tuple[str, ...] = ("eve_retrieval",)
DEFAULT_K = 5
DEFAULT_TIMEOUT = 30.0
DEFAULT_STREAM_TIMEOUT = 300.0


@dataclass(frozen=True)
class EVEConfig:
    """Resolved runtime configuration for communicating with the ESA EVE API."""

    base_url: str = DEFAULT_EVE_BASE_URL
    api_key: str | None = None
    key_source: str | None = None
    base_url_source: str = "default"


def _read_global_eve_credentials(home_dir: Path | None = None) -> tuple[dict[str, Any], Path]:
    home = (home_dir or Path.home()).expanduser().resolve()
    cred_path = home / ".config" / "eve" / "credentials.json"
    if not cred_path.is_file():
        return {}, cred_path
    with contextlib.suppress(OSError, json.JSONDecodeError):
        raw = json.loads(cred_path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            return raw, cred_path
    return {}, cred_path


def _clean_opt_str(value: Any) -> str | None:
    if isinstance(value, str):
        cleaned = value.strip()
        return cleaned or None
    return None


def resolve_eve_config(
    *,
    base_url: str | None = None,
    api_key: str | None = None,
    home_dir: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> EVEConfig:
    """Resolve EVE API credentials and base URL.

    Precedence:
    1. Explicit function arguments (``api_key``, ``base_url``).
    2. Environment variables (``EVE_API_KEY``, ``EVE_BASE_URL``).
    3. Persistent global file ``~/.config/eve/credentials.json``
       (mounted read-only at ``/root/.config/eve/credentials.json`` inside Docker).
    4. Default production base URL (``https://eve-chat.chat/api``).
    """
    environ = env if env is not None else os.environ
    file_data, cred_path = _read_global_eve_credentials(home_dir=home_dir)

    resolved_key: str | None = None
    key_source: str | None = None
    if api_key and api_key.strip():
        resolved_key = api_key.strip()
        key_source = "argument"
    elif environ.get("EVE_API_KEY", "").strip():
        resolved_key = environ["EVE_API_KEY"].strip()
        key_source = "EVE_API_KEY"
    else:
        file_key = _clean_opt_str(file_data.get("api_key"))
        if file_key:
            resolved_key = file_key
            key_source = str(cred_path)

    resolved_url = DEFAULT_EVE_BASE_URL
    url_source = "default"
    if base_url and base_url.strip():
        resolved_url = base_url.strip().rstrip("/")
        url_source = "argument"
    elif environ.get("EVE_BASE_URL", "").strip():
        resolved_url = environ["EVE_BASE_URL"].strip().rstrip("/")
        url_source = "EVE_BASE_URL"
    else:
        file_url = _clean_opt_str(file_data.get("base_url"))
        if file_url:
            resolved_url = file_url.rstrip("/")
            url_source = str(cred_path)

    return EVEConfig(
        base_url=resolved_url,
        api_key=resolved_key,
        key_source=key_source,
        base_url_source=url_source,
    )

"""Google Earth Engine access verification and interactive credential setup (stdlib-only)."""

from __future__ import annotations

import contextlib
import getpass
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any, TextIO

from geostars_core.installer.manifest import ContainerManifest

DEFAULT_EE_SCOPES: tuple[str, ...] = (
    "https://www.googleapis.com/auth/earthengine",
    "https://www.googleapis.com/auth/cloud-platform",
)

GEE_ENV_VARS: tuple[str, ...] = (
    "GEE_PROJECT",
    "EARTHENGINE_PROJECT",
    "GEE_SERVICE_ACCOUNT",
    "EE_SERVICE_ACCOUNT",
    "GEE_PRIVATE_KEY_PATH",
    "GOOGLE_APPLICATION_CREDENTIALS",
)

_GEE_ENV_PASSTHROUGH_MARKERS = frozenset({"GEE_PROJECT", "EARTHENGINE_PROJECT"})
_GEE_COMPONENT_NAMES = frozenset({"geostars-gee-analysis", "geostars-sanity"})
_PROBE_IMAGES: tuple[tuple[str, str], ...] = (
    (
        "geostars-skill-geostars-gee-analysis:latest",
        (
            "import json, ee; "
            "from geostars_gee_analysis.auth import initialize_gee; "
            "proj = initialize_gee(); "
            "val = ee.Number(1).getInfo(); "
            'print(json.dumps({"ok": True, "project": proj, "probe": val}))'
        ),
    ),
    (
        "geostars-mcp-geostars-sanity:latest",
        (
            "import json, ee; "
            "from geostars_sanity_mcp.gee_client import initialize_gee_headless; "
            "proj = initialize_gee_headless(); "
            "val = ee.Number(1).getInfo(); "
            'print(json.dumps({"ok": True, "project": proj, "probe": val}))'
        ),
    ),
)

_PEM_BEGIN_MARKER = "-----BEGIN "
_PEM_END_MARKER = "-----END "


class GEEAuthMethod(StrEnum):
    """Detected Google Earth Engine authentication method."""

    SERVICE_ACCOUNT_ENV = "service_account_env"
    ADC_ENV = "adc_env"
    SERVICE_ACCOUNT_FILE = "service_account_file"
    EARTHENGINE_OAUTH = "earthengine_oauth"
    GCLOUD_ADC = "gcloud_adc"
    NONE = "none"


_AUTH_METHOD_LABELS: dict[GEEAuthMethod, str] = {
    GEEAuthMethod.SERVICE_ACCOUNT_ENV: "Service Account Key (from environment variable)",
    GEEAuthMethod.ADC_ENV: "Google Cloud ADC (from environment variable)",
    GEEAuthMethod.SERVICE_ACCOUNT_FILE: (
        "Persistent Service Account Key (~/.config/earthengine/service_account.json)"
    ),
    GEEAuthMethod.EARTHENGINE_OAUTH: (
        "Earth Engine User OAuth (~/.config/earthengine/credentials)"
    ),
    GEEAuthMethod.GCLOUD_ADC: (
        "Google Cloud Application Default Credentials "
        "(~/.config/gcloud/application_default_credentials.json)"
    ),
    GEEAuthMethod.NONE: "None configured",
}


@dataclass(frozen=True)
class DiscoveredGEECredentials:
    """Structured summary of GEE credentials discovered in the host environment."""

    found: bool
    auth_method: GEEAuthMethod
    credential_path: Path | None = None
    project: str | None = None
    project_source: str | None = None
    account: str | None = None
    client_id: str | None = None
    scopes: tuple[str, ...] = ()
    env_vars: dict[str, str] = field(default_factory=dict)
    masked_fields: dict[str, str] = field(default_factory=dict)
    has_secret_material: bool = False
    parse_error: str | None = None


@dataclass(frozen=True)
class GEEAccessCheckResult:
    """Outcome of checking whether GEE credentials provide live Earth Engine access."""

    has_access: bool
    probe_mode: str  # "docker_live" | "local_only" | "skipped"
    discovered: DiscoveredGEECredentials
    verified_project: str | None = None
    error: str | None = None
    setup_written_path: Path | None = None


def needs_gee_access(components: Sequence[ContainerManifest]) -> bool:
    """Return ``True`` if any selected component uses Google Earth Engine."""
    for comp in components:
        if comp.name in _GEE_COMPONENT_NAMES:
            return True
        if any(var in _GEE_ENV_PASSTHROUGH_MARKERS for var in comp.env_passthrough):
            return True
        if any("earthengine" in m.host_path for m in comp.mounts):
            return True
    return False


def mask_secret(value: str) -> str:
    """Return a terminal-safe redacted preview of a sensitive token or key."""
    cleaned = value.strip()
    if not cleaned:
        return ""
    if "PRIVATE KEY" in cleaned:
        return "[PEM private key present, redacted]"
    if len(cleaned) <= 4:
        return "**** (redacted)"
    if len(cleaned) <= 10:
        return f"{cleaned[:2]}...{cleaned[-2:]} (redacted)"
    return f"{cleaned[:4]}...{cleaned[-4:]} (redacted)"


def _read_json_dict(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"Failed to read JSON from '{path}': {exc}"
    if not isinstance(loaded, dict):
        return None, f"Credential file '{path}' must contain a JSON object."
    return loaded, None


def _clean_str(value: Any) -> str | None:
    if isinstance(value, (str, int)) and not isinstance(value, bool):
        text = str(value).strip()
        return text or None
    return None


def _extract_scopes(data: Mapping[str, Any]) -> tuple[str, ...]:
    raw = data.get("scopes")
    if isinstance(raw, list):
        return tuple(str(item).strip() for item in raw if str(item).strip())
    if isinstance(raw, str) and raw.strip():
        return tuple(raw.split())
    return ()


def discover_gee_credentials(
    *,
    home_dir: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> DiscoveredGEECredentials:
    """Inspect host environment and standard global paths for GEE credentials.

    Mirrors the exact precedence order used by ``geostars_gee_analysis.auth`` and
    ``geostars_sanity_mcp.gee_client``:
    1. ``GEE_PRIVATE_KEY_PATH`` / ``GOOGLE_APPLICATION_CREDENTIALS`` JSON file.
    2. ``~/.config/earthengine/service_account.json`` (persistent GeoSTARS service account).
    3. ``~/.config/earthengine/credentials`` (Earth Engine User OAuth).
    4. ``~/.config/gcloud/application_default_credentials.json`` (Google Cloud ADC).
    """
    environ = env if env is not None else os.environ
    home = (home_dir or Path.home()).expanduser().resolve()

    active_env: dict[str, str] = {}
    for var in GEE_ENV_VARS:
        raw_val = environ.get(var, "").strip()
        if raw_val:
            active_env[var] = raw_val

    env_project: str | None = None
    env_project_var: str | None = None
    for var in ("GEE_PROJECT", "EARTHENGINE_PROJECT"):
        val = active_env.get(var)
        if val:
            env_project = val
            env_project_var = var
            break

    env_sa = active_env.get("GEE_SERVICE_ACCOUNT") or active_env.get("EE_SERVICE_ACCOUNT")

    # Helper to read optional gcloud ADC quota project for Level 3 fallback
    adc_path = home / ".config" / "gcloud" / "application_default_credentials.json"
    adc_data: dict[str, Any] | None = None
    adc_err: str | None = None
    if adc_path.is_file():
        adc_data, adc_err = _read_json_dict(adc_path)

    # 1. Explicit environment credential file
    for key_var in ("GEE_PRIVATE_KEY_PATH", "GOOGLE_APPLICATION_CREDENTIALS"):
        raw_key = active_env.get(key_var)
        if not raw_key:
            continue
        key_path = Path(os.path.expandvars(os.path.expanduser(raw_key))).resolve()
        if key_path.is_file():
            data, err = _read_json_dict(key_path)
            if err is not None or data is None:
                return DiscoveredGEECredentials(
                    found=True,
                    auth_method=GEEAuthMethod.SERVICE_ACCOUNT_ENV,
                    credential_path=key_path,
                    project=env_project,
                    project_source=env_project_var,
                    env_vars=active_env,
                    parse_error=err,
                )
            cred_type = _clean_str(data.get("type"))
            if cred_type == "authorized_user":
                return _build_adc_discovered(
                    auth_method=GEEAuthMethod.ADC_ENV,
                    cred_path=key_path,
                    data=data,
                    env_project=env_project,
                    env_project_var=env_project_var,
                    active_env=active_env,
                )
            return _build_sa_discovered(
                auth_method=GEEAuthMethod.SERVICE_ACCOUNT_ENV,
                cred_path=key_path,
                data=data,
                env_project=env_project,
                env_project_var=env_project_var,
                env_sa=env_sa,
                active_env=active_env,
            )

    # 2. Persistent global service account file (~/.config/earthengine/service_account.json)
    ee_sa_path = home / ".config" / "earthengine" / "service_account.json"
    if ee_sa_path.is_file():
        data, err = _read_json_dict(ee_sa_path)
        if err is not None or data is None:
            return DiscoveredGEECredentials(
                found=True,
                auth_method=GEEAuthMethod.SERVICE_ACCOUNT_FILE,
                credential_path=ee_sa_path,
                project=env_project,
                project_source=env_project_var,
                env_vars=active_env,
                parse_error=err,
            )
        return _build_sa_discovered(
            auth_method=GEEAuthMethod.SERVICE_ACCOUNT_FILE,
            cred_path=ee_sa_path,
            data=data,
            env_project=env_project,
            env_project_var=env_project_var,
            env_sa=env_sa,
            active_env=active_env,
        )

    # 3. Persistent Earth Engine User OAuth credentials (~/.config/earthengine/credentials)
    ee_cred_path = home / ".config" / "earthengine" / "credentials"
    if ee_cred_path.is_file():
        data, err = _read_json_dict(ee_cred_path)
        if err is not None or data is None:
            return DiscoveredGEECredentials(
                found=True,
                auth_method=GEEAuthMethod.EARTHENGINE_OAUTH,
                credential_path=ee_cred_path,
                project=env_project,
                project_source=env_project_var,
                env_vars=active_env,
                parse_error=err,
            )
        file_proj = (
            _clean_str(data.get("project"))
            or _clean_str(data.get("quota_project_id"))
            or _clean_str(data.get("project_id"))
        )
        adc_proj = _clean_str(adc_data.get("quota_project_id")) if adc_data else None
        if env_project:
            project, proj_src = env_project, env_project_var
        elif file_proj:
            project, proj_src = file_proj, str(ee_cred_path)
        elif adc_proj:
            project, proj_src = adc_proj, str(adc_path)
        else:
            project, proj_src = None, None

        refresh_tok = _clean_str(data.get("refresh_token"))
        client_secret = _clean_str(data.get("client_secret"))
        masked: dict[str, str] = {}
        if refresh_tok:
            masked["refresh_token"] = mask_secret(refresh_tok)
        if client_secret:
            masked["client_secret"] = mask_secret(client_secret)

        return DiscoveredGEECredentials(
            found=True,
            auth_method=GEEAuthMethod.EARTHENGINE_OAUTH,
            credential_path=ee_cred_path,
            project=project,
            project_source=proj_src,
            account=_clean_str(data.get("account")),
            client_id=_clean_str(data.get("client_id")),
            scopes=_extract_scopes(data),
            env_vars=active_env,
            masked_fields=masked,
            has_secret_material=bool(refresh_tok),
        )

    # 4. Persistent Google Cloud ADC (~/.config/gcloud/application_default_credentials.json)
    if adc_path.is_file():
        if adc_err is not None or adc_data is None:
            return DiscoveredGEECredentials(
                found=True,
                auth_method=GEEAuthMethod.GCLOUD_ADC,
                credential_path=adc_path,
                project=env_project,
                project_source=env_project_var,
                env_vars=active_env,
                parse_error=adc_err,
            )
        return _build_adc_discovered(
            auth_method=GEEAuthMethod.GCLOUD_ADC,
            cred_path=adc_path,
            data=adc_data,
            env_project=env_project,
            env_project_var=env_project_var,
            active_env=active_env,
        )

    return DiscoveredGEECredentials(
        found=False,
        auth_method=GEEAuthMethod.NONE,
        project=env_project,
        project_source=env_project_var,
        account=env_sa,
        env_vars=active_env,
    )


def _build_sa_discovered(
    *,
    auth_method: GEEAuthMethod,
    cred_path: Path,
    data: Mapping[str, Any],
    env_project: str | None,
    env_project_var: str | None,
    env_sa: str | None,
    active_env: dict[str, str],
) -> DiscoveredGEECredentials:
    file_proj = _clean_str(data.get("project_id"))
    if env_project:
        project, proj_src = env_project, env_project_var
    elif file_proj:
        project, proj_src = file_proj, str(cred_path)
    else:
        project, proj_src = None, None

    account = env_sa or _clean_str(data.get("client_email"))
    priv_key = _clean_str(data.get("private_key"))
    priv_key_id = _clean_str(data.get("private_key_id"))
    masked: dict[str, str] = {}
    if priv_key_id:
        masked["private_key_id"] = mask_secret(priv_key_id)
    if priv_key:
        masked["private_key"] = mask_secret(priv_key)

    return DiscoveredGEECredentials(
        found=True,
        auth_method=auth_method,
        credential_path=cred_path,
        project=project,
        project_source=proj_src,
        account=account,
        client_id=_clean_str(data.get("client_id")),
        env_vars=active_env,
        masked_fields=masked,
        has_secret_material=bool(priv_key and account),
    )


def _build_adc_discovered(
    *,
    auth_method: GEEAuthMethod,
    cred_path: Path,
    data: Mapping[str, Any],
    env_project: str | None,
    env_project_var: str | None,
    active_env: dict[str, str],
) -> DiscoveredGEECredentials:
    file_proj = _clean_str(data.get("quota_project_id"))
    if env_project:
        project, proj_src = env_project, env_project_var
    elif file_proj:
        project, proj_src = file_proj, str(cred_path)
    else:
        project, proj_src = None, None

    refresh_tok = _clean_str(data.get("refresh_token"))
    client_secret = _clean_str(data.get("client_secret"))
    masked: dict[str, str] = {}
    if client_secret:
        masked["client_secret"] = mask_secret(client_secret)
    if refresh_tok:
        masked["refresh_token"] = mask_secret(refresh_tok)

    return DiscoveredGEECredentials(
        found=True,
        auth_method=auth_method,
        credential_path=cred_path,
        project=project,
        project_source=proj_src,
        account=_clean_str(data.get("account")),
        client_id=_clean_str(data.get("client_id")),
        env_vars=active_env,
        masked_fields=masked,
        has_secret_material=bool(refresh_tok),
    )


def format_gee_credentials(
    creds: DiscoveredGEECredentials,
    *,
    verified_project: str | None = None,
) -> str:
    """Format discovered GEE credentials cleanly for terminal display (secrets redacted)."""
    lines: list[str] = [
        f"  Auth method : {_AUTH_METHOD_LABELS[creds.auth_method]}",
    ]
    if creds.credential_path is not None:
        lines.append(f"  File path   : {creds.credential_path}")
    effective_project = verified_project or creds.project
    if effective_project:
        src_hint = f" (from {creds.project_source})" if creds.project_source else ""
        lines.append(f"  GCP project : {effective_project}{src_hint}")
    else:
        lines.append("  GCP project : <not configured>")
    if creds.account:
        lines.append(f"  Account     : {creds.account}")
    if creds.client_id:
        lines.append(f"  Client ID   : {creds.client_id}")
    if creds.scopes:
        lines.append(f"  Scopes      : {', '.join(creds.scopes)}")
    for key, val in creds.masked_fields.items():
        lines.append(f"  {key:<11} : {val}")
    if creds.env_vars:
        env_summary = ", ".join(f"{k}={v}" for k, v in sorted(creds.env_vars.items()))
        lines.append(f"  Env vars    : {env_summary}")
    if creds.parse_error:
        lines.append(f"  Parse error : {creds.parse_error}")
    return "\n".join(lines)


def _select_available_probe_image(
    explicit_image: str | None = None,
) -> tuple[str, str] | None:
    if shutil.which("docker") is None:
        return None
    candidates: list[tuple[str, str]] = []
    if explicit_image:
        for img, snippet in _PROBE_IMAGES:
            if img == explicit_image:
                candidates.append((img, snippet))
                break
        if not candidates:
            candidates.append((explicit_image, _PROBE_IMAGES[0][1]))
    candidates.extend(pair for pair in _PROBE_IMAGES if pair not in candidates)

    for image, snippet in candidates:
        res = subprocess.run(
            ["docker", "image", "inspect", image],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0:
            return image, snippet
    return None


def probe_gee_access(
    *,
    home_dir: Path | None = None,
    env: Mapping[str, str] | None = None,
    docker_image: str | None = None,
    dry_run: bool = False,
    timeout: int = 30,
) -> GEEAccessCheckResult:
    """Verify GEE access via local inspection plus live containerized API probe when available."""
    environ = env if env is not None else os.environ
    home = (home_dir or Path.home()).expanduser().resolve()
    discovered = discover_gee_credentials(home_dir=home, env=environ)

    if discovered.parse_error:
        return GEEAccessCheckResult(
            has_access=False,
            probe_mode="local_only",
            discovered=discovered,
            error=discovered.parse_error,
        )

    if not discovered.found or not discovered.has_secret_material:
        return GEEAccessCheckResult(
            has_access=False,
            probe_mode="local_only",
            discovered=discovered,
            error=(
                "No valid Google Earth Engine credentials found in environment variables, "
                "~/.config/earthengine, or ~/.config/gcloud."
            ),
        )

    if not discovered.project:
        return GEEAccessCheckResult(
            has_access=False,
            probe_mode="local_only",
            discovered=discovered,
            error=(
                "Credentials found, but no Google Cloud Project ID is configured "
                "(missing 'project' / 'quota_project_id' and GEE_PROJECT / EARTHENGINE_PROJECT)."
            ),
        )

    if dry_run:
        return GEEAccessCheckResult(
            has_access=True,
            probe_mode="local_only",
            discovered=discovered,
            verified_project=discovered.project,
        )

    probe_target = _select_available_probe_image(docker_image)
    if probe_target is None:
        return GEEAccessCheckResult(
            has_access=True,
            probe_mode="local_only",
            discovered=discovered,
            verified_project=discovered.project,
        )

    image, snippet = probe_target
    cmd: list[str] = ["docker", "run", "--rm", "--init", "--network", "bridge"]

    ee_dir = home / ".config" / "earthengine"
    if ee_dir.exists():
        cmd.extend(["-v", f"{ee_dir}:/root/.config/earthengine:ro"])
    gcloud_dir = home / ".config" / "gcloud"
    if gcloud_dir.exists():
        cmd.extend(["-v", f"{gcloud_dir}:/root/.config/gcloud:ro"])

    for var in ("GEE_PROJECT", "EARTHENGINE_PROJECT", "GEE_SERVICE_ACCOUNT", "EE_SERVICE_ACCOUNT"):
        val = environ.get(var, "").strip()
        if val:
            cmd.extend(["-e", f"{var}={val}"])

    for file_var in ("GOOGLE_APPLICATION_CREDENTIALS", "GEE_PRIVATE_KEY_PATH"):
        raw_file = environ.get(file_var, "").strip()
        if raw_file:
            host_file = Path(os.path.expandvars(os.path.expanduser(raw_file))).resolve()
            if host_file.is_file():
                secret_dest = f"/run/geostars_secrets/{file_var}"
                cmd.extend(["-v", f"{host_file}:{secret_dest}:ro"])
                cmd.extend(["-e", f"{file_var}={secret_dest}"])

    cmd.extend([image, "python", "-c", snippet])
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return GEEAccessCheckResult(
            has_access=False,
            probe_mode="docker_live",
            discovered=discovered,
            error=f"Live GEE probe failed to execute: {exc}",
        )

    if proc.returncode == 0:
        verified_proj = discovered.project
        for line in reversed(proc.stdout.splitlines()):
            line_s = line.strip()
            if not line_s:
                continue
            with contextlib.suppress(json.JSONDecodeError):
                parsed = json.loads(line_s)
                if isinstance(parsed, dict) and parsed.get("ok"):
                    verified_proj = _clean_str(parsed.get("project")) or verified_proj
                    return GEEAccessCheckResult(
                        has_access=True,
                        probe_mode="docker_live",
                        discovered=discovered,
                        verified_project=verified_proj,
                    )
        return GEEAccessCheckResult(
            has_access=True,
            probe_mode="docker_live",
            discovered=discovered,
            verified_project=verified_proj,
        )

    err_lines = [ln.strip() for ln in proc.stderr.splitlines() if ln.strip()]
    err_msg = (
        err_lines[-1]
        if err_lines
        else (proc.stdout.strip() or f"exit code {proc.returncode}")
    )
    return GEEAccessCheckResult(
        has_access=False,
        probe_mode="docker_live",
        discovered=discovered,
        error=err_msg,
    )


def _read_line(
    prompt: str,
    read_fn: Callable[[str], str],
    stream: TextIO,
) -> str | None:
    stream.write(prompt)
    stream.flush()
    try:
        return read_fn("").strip()
    except (EOFError, KeyboardInterrupt, OSError):
        stream.write("\n")
        stream.flush()
        return None


def _read_secret_line(
    prompt: str,
    *,
    input_fn: Callable[[str], str] | None,
    secret_input_fn: Callable[[str], str] | None,
    stream: TextIO,
) -> str | None:
    stream.write(prompt)
    stream.flush()
    try:
        if secret_input_fn is not None:
            return secret_input_fn("").strip()
        if input_fn is not None:
            return input_fn("").strip()
        if sys.stdin.isatty():
            return getpass.getpass(prompt="", stream=stream).strip()
        return input("").strip()
    except (EOFError, KeyboardInterrupt, OSError):
        stream.write("\n")
        stream.flush()
        return None


def _prompt_yes_no(
    prompt: str,
    read_fn: Callable[[str], str],
    stream: TextIO,
    *,
    default: bool = False,
) -> bool:
    suffix = " [Y/n]: " if default else " [y/N]: "
    while True:
        raw = _read_line(f"{prompt}{suffix}", read_fn, stream)
        if raw is None:
            return False
        if not raw:
            return default
        lower = raw.lower()
        if lower in {"y", "yes"}:
            return True
        if lower in {"n", "no"}:
            return False
        stream.write("Please answer 'y' (yes) or 'n' (no).\n")


def _prompt_required_field(
    label: str,
    read_fn: Callable[[str], str],
    stream: TextIO,
    *,
    default: str | None = None,
    secret: bool = False,
    input_fn: Callable[[str], str] | None = None,
    secret_input_fn: Callable[[str], str] | None = None,
    validator: Callable[[str], str | None] | None = None,
) -> str | None:
    hint = (
        f" [Enter to keep existing: {mask_secret(default) if secret else default}]"
        if default
        else ""
    )
    while True:
        if secret:
            raw = _read_secret_line(
                f"  {label}{hint}: ",
                input_fn=input_fn,
                secret_input_fn=secret_input_fn,
                stream=stream,
            )
        else:
            raw = _read_line(f"  {label}{hint}: ", read_fn, stream)
        if raw is None:
            return None
        val = raw if raw else (default or "")
        if not val:
            stream.write(f"  {label} is required. Enter a value (or Ctrl+C to cancel).\n")
            continue
        if validator is not None:
            err = validator(val)
            if err is not None:
                stream.write(f"  {err}\n")
                continue
        return val


def _prompt_optional_field(
    label: str,
    read_fn: Callable[[str], str],
    stream: TextIO,
    *,
    default: str | None = None,
    secret: bool = False,
    input_fn: Callable[[str], str] | None = None,
    secret_input_fn: Callable[[str], str] | None = None,
) -> str | None:
    if default:
        shown = mask_secret(default) if secret else default
        prompt = f"  {label} (optional) [Enter to keep: {shown}]: "
    else:
        prompt = f"  {label} (optional, press Enter to skip): "
    if secret:
        raw = _read_secret_line(
            prompt,
            input_fn=input_fn,
            secret_input_fn=secret_input_fn,
            stream=stream,
        )
    else:
        raw = _read_line(prompt, read_fn, stream)
    if raw is None:
        return None
    return raw if raw else (default or "")


def _prompt_private_key(
    read_fn: Callable[[str], str],
    stream: TextIO,
    *,
    default: str | None = None,
) -> str | None:
    """Prompt for a PEM private key (escaped single-line, multi-line PEM, or file path)."""
    hint = " [Enter to keep existing]" if default else ""
    stream.write(
        "  Private Key PEM (paste single-line \\n-escaped PEM, multi-line PEM block,\n"
        f"  or a path to a downloaded .json/.pem key file){hint}:\n"
    )
    while True:
        first = _read_line("  > ", read_fn, stream)
        if first is None:
            return None
        if not first:
            if default:
                return default
            stream.write("  Private Key is required.\n")
            continue

        # Support reading key from an existing local .pem or service-account .json file
        candidate_path = Path(os.path.expandvars(os.path.expanduser(first)))
        if _PEM_BEGIN_MARKER not in first and candidate_path.is_file():
            try:
                text = candidate_path.read_text(encoding="utf-8")
                if candidate_path.suffix.lower() == ".json":
                    parsed = json.loads(text)
                    if isinstance(parsed, dict) and isinstance(parsed.get("private_key"), str):
                        return str(parsed["private_key"])
                    stream.write(
                        f"  JSON file '{candidate_path}' does not contain a 'private_key' field.\n"
                    )
                    continue
                if _PEM_BEGIN_MARKER in text:
                    return text
            except (OSError, json.JSONDecodeError) as exc:
                stream.write(f"  Could not read key file '{candidate_path}': {exc}\n")
                continue

        unescaped = first.replace("\\n", "\n")
        if _PEM_BEGIN_MARKER in unescaped and _PEM_END_MARKER in unescaped:
            return unescaped if unescaped.endswith("\n") else unescaped + "\n"

        if _PEM_BEGIN_MARKER in unescaped:
            pem_lines = [unescaped]
            while True:
                nxt = _read_line("", read_fn, stream)
                if nxt is None:
                    return None
                pem_lines.append(nxt)
                if _PEM_END_MARKER in nxt:
                    return "\n".join(pem_lines) + "\n"

        stream.write(
            "  Invalid private key. Paste a PEM block starting with '-----BEGIN PRIVATE KEY-----' "
            "or a valid .json/.pem file path.\n"
        )


def _atomic_write_private_json(path: Path, payload: Mapping[str, Any]) -> None:
    """Atomically write credential JSON with owner-only permissions (dir 0700, file 0600)."""
    parent = path.parent
    if not parent.exists():
        parent.mkdir(parents=True, exist_ok=True)
        with contextlib.suppress(OSError):
            os.chmod(parent, 0o700)

    content = json.dumps(payload, indent=2) + "\n"
    fd, tmp_name = tempfile.mkstemp(dir=parent, prefix=".geostars_gee_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.chmod(tmp_name, 0o600)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _load_existing_json_if_present(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    data, _ = _read_json_dict(path)
    return data if data is not None else {}


def _write_oauth_guide(stream: TextIO) -> None:
    stream.write(
        "\nHow to obtain Earth Engine User OAuth credentials:\n"
        "  1. Create or choose a Google Cloud Project in https://console.cloud.google.com/\n"
        "     and note its Project ID (for example: my-gee-project-123).\n"
        "  2. Enable the Earth Engine API (earthengine.googleapis.com) and register your\n"
        "     project at https://code.earthengine.google.com/register .\n"
        "  3. Ensure your account has the Service Usage Consumer role\n"
        "     (roles/serviceusage.serviceUsageConsumer) on that project.\n"
        "  4. Obtain an OAuth refresh_token using either:\n"
        "       earthengine authenticate\n"
        "     or via Docker (no host install needed):\n"
        "       docker run -it --rm -v ~/.config/earthengine:/root/.config/earthengine \\\n"
        "         geostars-skill-geostars-gee-analysis:latest \\\n"
        "         earthengine authenticate --auth_mode=notebook\n"
        "     (This saves a refresh_token inside ~/.config/earthengine/credentials.)\n\n"
        "Enter each credential item below:\n"
    )


def _write_sa_guide(stream: TextIO) -> None:
    stream.write(
        "\nHow to obtain a Google Cloud Service Account JSON key for Earth Engine:\n"
        "  1. In Google Cloud Console -> IAM & Admin -> Service Accounts, create a service\n"
        "     account inside your Earth Engine-registered GCP project.\n"
        "  2. Grant it roles: Earth Engine Resource Admin (or Viewer) AND\n"
        "     Service Usage Consumer (roles/serviceusage.serviceUsageConsumer).\n"
        "  3. Register the service account email with Earth Engine.\n"
        "  4. Open the service account -> Keys -> Add Key -> Create new key -> JSON,\n"
        "     and note the fields from the downloaded JSON file.\n\n"
        "Enter each credential item below:\n"
    )


def _write_adc_guide(stream: TextIO) -> None:
    stream.write(
        "\nHow to obtain Google Cloud Application Default Credentials (ADC):\n"
        "  1. Register your GCP project with Earth Engine and enable the Earth Engine API.\n"
        "  2. Run:\n"
        "       gcloud auth application-default login \\\n"
        "         --scopes=https://www.googleapis.com/auth/earthengine,"
        "https://www.googleapis.com/auth/cloud-platform\n"
        "       gcloud auth application-default set-quota-project <YOUR_PROJECT_ID>\n"
        "  3. Read quota_project_id, client_id, client_secret, and refresh_token from\n"
        "     your generated ADC JSON.\n\n"
        "Enter each credential item below:\n"
    )


def _format_pending_payload_summary(
    target_path: Path,
    payload: Mapping[str, Any],
    *,
    secret_keys: frozenset[str],
) -> str:
    lines: list[str] = [
        f"\nTarget global credential file: {target_path} (permissions: 0600)",
    ]
    if target_path.exists():
        lines.append("  Note: This will overwrite the existing file at the path above.")
    lines.append("  Fields to be written:")
    for key, val in payload.items():
        if key in secret_keys and isinstance(val, str):
            shown = mask_secret(val)
        elif isinstance(val, list):
            shown = ", ".join(str(x) for x in val)
        else:
            shown = str(val)
        lines.append(f"    {key}: {shown}")
    return "\n".join(lines) + "\n"


def prompt_gee_credential_setup(
    *,
    home_dir: Path | None = None,
    existing: DiscoveredGEECredentials | None = None,
    input_fn: Callable[[str], str] | None = None,
    secret_input_fn: Callable[[str], str] | None = None,
    out: TextIO | None = None,
) -> Path | None:
    """Interactively guide the user through setting up persistent global GEE credentials."""
    stream = out if out is not None else sys.stderr
    read_fn = input_fn if input_fn is not None else input
    home = (home_dir or Path.home()).expanduser().resolve()

    wants_help = _prompt_yes_no(
        "\nWould you like help setting up Google Earth Engine credentials now?",
        read_fn,
        stream,
        default=False,
    )
    if not wants_help:
        stream.write(
            "[gee] Skipping GEE credential setup. Re-run ./scripts/install.sh anytime to "
            "configure Google Earth Engine access.\n"
        )
        return None

    stream.write(
        "\nSelect Google Earth Engine credential type to configure:\n"
        "  1) Earth Engine User OAuth (~/.config/earthengine/credentials) [Recommended]\n"
        "  2) GCP Service Account Key (~/.config/earthengine/service_account.json)\n"
        "  3) Google Cloud ADC (~/.config/gcloud/application_default_credentials.json)\n"
    )
    choice: str | None = None
    while choice is None:
        raw_choice = _read_line("Choice [1-3]: ", read_fn, stream)
        if raw_choice is None:
            stream.write("[gee] Setup cancelled.\n")
            return None
        norm = raw_choice.lower()
        if norm in {"1", "oauth", "earthengine", "ee"}:
            choice = "oauth"
        elif norm in {"2", "service_account", "sa", "service-account"}:
            choice = "sa"
        elif norm in {"3", "adc", "gcloud"}:
            choice = "adc"
        else:
            stream.write(f"Invalid selection {raw_choice!r}. Enter 1, 2, or 3.\n")

    existing_proj = existing.project if existing is not None else None
    target_path: Path
    payload: dict[str, Any]
    secret_keys: frozenset[str]

    if choice == "oauth":
        target_path = home / ".config" / "earthengine" / "credentials"
        prev = _load_existing_json_if_present(target_path)
        _write_oauth_guide(stream)

        project = _prompt_required_field(
            "GCP Project ID",
            read_fn,
            stream,
            default=_clean_str(prev.get("project")) or existing_proj,
        )
        if project is None:
            stream.write("[gee] Setup cancelled.\n")
            return None

        refresh_token = _prompt_required_field(
            "OAuth Refresh Token",
            read_fn,
            stream,
            default=_clean_str(prev.get("refresh_token")),
            secret=True,
            input_fn=input_fn,
            secret_input_fn=secret_input_fn,
        )
        if refresh_token is None:
            stream.write("[gee] Setup cancelled.\n")
            return None

        client_id = _prompt_optional_field(
            "Custom OAuth Client ID",
            read_fn,
            stream,
            default=_clean_str(prev.get("client_id")),
        )
        if client_id is None:
            stream.write("[gee] Setup cancelled.\n")
            return None

        client_secret = ""
        if client_id:
            opt_secret = _prompt_optional_field(
                "Custom OAuth Client Secret",
                read_fn,
                stream,
                default=_clean_str(prev.get("client_secret")),
                secret=True,
                input_fn=input_fn,
                secret_input_fn=secret_input_fn,
            )
            if opt_secret is None:
                stream.write("[gee] Setup cancelled.\n")
                return None
            client_secret = opt_secret

        payload = {
            "refresh_token": refresh_token,
            "scopes": list(_extract_scopes(prev) or DEFAULT_EE_SCOPES),
            "project": project,
        }
        if client_id:
            payload["client_id"] = client_id
        if client_secret:
            payload["client_secret"] = client_secret
        secret_keys = frozenset({"refresh_token", "client_secret"})

    elif choice == "sa":
        target_path = home / ".config" / "earthengine" / "service_account.json"
        prev = _load_existing_json_if_present(target_path)
        _write_sa_guide(stream)

        project_id = _prompt_required_field(
            "GCP Project ID (project_id)",
            read_fn,
            stream,
            default=_clean_str(prev.get("project_id")) or existing_proj,
        )
        if project_id is None:
            stream.write("[gee] Setup cancelled.\n")
            return None

        client_email = _prompt_required_field(
            "Service Account Email (client_email)",
            read_fn,
            stream,
            default=_clean_str(prev.get("client_email")),
            validator=lambda v: None if "@" in v else "Enter a valid service account email.",
        )
        if client_email is None:
            stream.write("[gee] Setup cancelled.\n")
            return None

        private_key_id = _prompt_optional_field(
            "Private Key ID (private_key_id)",
            read_fn,
            stream,
            default=_clean_str(prev.get("private_key_id")),
        )
        if private_key_id is None:
            stream.write("[gee] Setup cancelled.\n")
            return None

        private_key = _prompt_private_key(
            read_fn,
            stream,
            default=_clean_str(prev.get("private_key")),
        )
        if private_key is None:
            stream.write("[gee] Setup cancelled.\n")
            return None

        sa_client_id = _prompt_optional_field(
            "Client ID (client_id)",
            read_fn,
            stream,
            default=_clean_str(prev.get("client_id")),
        )
        if sa_client_id is None:
            stream.write("[gee] Setup cancelled.\n")
            return None

        payload = {
            "type": "service_account",
            "project_id": project_id,
            "private_key_id": private_key_id,
            "private_key": private_key,
            "client_email": client_email,
            "client_id": sa_client_id,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
            "universe_domain": "googleapis.com",
        }
        secret_keys = frozenset({"private_key", "private_key_id"})

    else:  # "adc"
        target_path = home / ".config" / "gcloud" / "application_default_credentials.json"
        prev = _load_existing_json_if_present(target_path)
        _write_adc_guide(stream)

        quota_project = _prompt_required_field(
            "GCP Quota Project ID (quota_project_id)",
            read_fn,
            stream,
            default=_clean_str(prev.get("quota_project_id")) or existing_proj,
        )
        if quota_project is None:
            stream.write("[gee] Setup cancelled.\n")
            return None

        adc_client_id = _prompt_required_field(
            "OAuth Client ID (client_id)",
            read_fn,
            stream,
            default=_clean_str(prev.get("client_id")),
        )
        if adc_client_id is None:
            stream.write("[gee] Setup cancelled.\n")
            return None

        adc_client_secret = _prompt_required_field(
            "OAuth Client Secret (client_secret)",
            read_fn,
            stream,
            default=_clean_str(prev.get("client_secret")),
            secret=True,
            input_fn=input_fn,
            secret_input_fn=secret_input_fn,
        )
        if adc_client_secret is None:
            stream.write("[gee] Setup cancelled.\n")
            return None

        adc_refresh_token = _prompt_required_field(
            "OAuth Refresh Token (refresh_token)",
            read_fn,
            stream,
            default=_clean_str(prev.get("refresh_token")),
            secret=True,
            input_fn=input_fn,
            secret_input_fn=secret_input_fn,
        )
        if adc_refresh_token is None:
            stream.write("[gee] Setup cancelled.\n")
            return None

        payload = {
            "type": "authorized_user",
            "client_id": adc_client_id,
            "client_secret": adc_client_secret,
            "refresh_token": adc_refresh_token,
            "quota_project_id": quota_project,
            "universe_domain": "googleapis.com",
        }
        secret_keys = frozenset({"client_secret", "refresh_token"})

    stream.write(_format_pending_payload_summary(target_path, payload, secret_keys=secret_keys))
    confirmed = _prompt_yes_no(
        f"Write these credentials to {target_path}?",
        read_fn,
        stream,
        default=False,
    )
    if not confirmed:
        stream.write("[gee] Cancelled — no credential file was written.\n")
        return None

    _atomic_write_private_json(target_path, payload)
    stream.write(f"[gee] Wrote global GEE credentials -> {target_path} (mode 0600)\n")
    return target_path


def ensure_gee_access(
    *,
    components: Sequence[ContainerManifest],
    home_dir: Path | None = None,
    env: Mapping[str, str] | None = None,
    dry_run: bool = False,
    skip_check: bool = False,
    input_fn: Callable[[str], str] | None = None,
    secret_input_fn: Callable[[str], str] | None = None,
    probe_fn: Callable[..., GEEAccessCheckResult] | None = None,
    out: TextIO | None = None,
) -> GEEAccessCheckResult | None:
    """Check GEE access during installation and offer guided credential setup if needed."""
    if skip_check or not needs_gee_access(components):
        return None

    stream = out if out is not None else sys.stderr
    run_probe = probe_fn if probe_fn is not None else probe_gee_access

    stream.write("\n[gee] Checking Google Earth Engine access...\n")
    result = run_probe(home_dir=home_dir, env=env, dry_run=dry_run)

    if result.has_access:
        mode_note = (
            "verified via live Earth Engine API probe"
            if result.probe_mode == "docker_live"
            else "existing local credentials detected (live API probe skipped)"
        )
        stream.write(f"[gee] Google Earth Engine access is ready ({mode_note}).\n")
        stream.write("[gee] Existing GEE credentials:\n")
        stream.write(
            format_gee_credentials(
                result.discovered,
                verified_project=result.verified_project,
            )
            + "\n"
        )
        return result

    stream.write(f"[gee] Google Earth Engine access check did not succeed: {result.error}\n")
    if result.discovered.found or result.discovered.env_vars:
        stream.write("[gee] Partial credentials currently detected:\n")
        stream.write(format_gee_credentials(result.discovered) + "\n")

    if dry_run:
        stream.write("[dry-run] Skipping interactive GEE credential setup.\n")
        return result

    written_path = prompt_gee_credential_setup(
        home_dir=home_dir,
        existing=result.discovered,
        input_fn=input_fn,
        secret_input_fn=secret_input_fn,
        out=stream,
    )
    if written_path is None:
        return result

    stream.write("[gee] Re-checking Google Earth Engine access with the new credentials...\n")
    recheck = run_probe(home_dir=home_dir, env=env, dry_run=False)
    final_result = GEEAccessCheckResult(
        has_access=recheck.has_access,
        probe_mode=recheck.probe_mode,
        discovered=recheck.discovered,
        verified_project=recheck.verified_project,
        error=recheck.error,
        setup_written_path=written_path,
    )
    if final_result.has_access:
        stream.write("[gee] Google Earth Engine access verified with your new credentials!\n")
        stream.write(
            format_gee_credentials(
                final_result.discovered,
                verified_project=final_result.verified_project,
            )
            + "\n"
        )
    else:
        stream.write(
            f"[gee] Credentials were saved to {written_path}, but live GEE verification "
            f"reported: {final_result.error}\n"
            "[gee] Double-check that the Earth Engine API is enabled and your account/project "
            "has roles/serviceusage.serviceUsageConsumer.\n"
        )
    return final_result

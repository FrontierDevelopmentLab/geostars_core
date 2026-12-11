"""ESA Earth Virtual Expert (EVE) API access verification and interactive setup (stdlib-only)."""

from __future__ import annotations

import contextlib
import getpass
import json
import os
import sys
import tempfile
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any, TextIO
from urllib.parse import urlparse

from geostars_core.installer.gee_setup import mask_secret
from geostars_core.installer.manifest import ContainerManifest

DEFAULT_EVE_BASE_URL = "https://eve-chat.chat/api"
EVE_ENV_VARS: tuple[str, ...] = ("EVE_API_KEY", "EVE_BASE_URL")
_EVE_COMPONENT_NAMES = frozenset({"geostars-eve"})

HttpGetFn = Callable[[str, Mapping[str, str], int], tuple[int, str]]


class EVEAuthMethod(StrEnum):
    """Detected ESA EVE authentication source."""

    ENV_API_KEY = "env_api_key"
    CREDENTIALS_FILE = "credentials_file"
    NONE = "none"


_EVE_AUTH_LABELS: dict[EVEAuthMethod, str] = {
    EVEAuthMethod.ENV_API_KEY: "API Key (EVE_API_KEY environment variable)",
    EVEAuthMethod.CREDENTIALS_FILE: "Global API Key File (~/.config/eve/credentials.json)",
    EVEAuthMethod.NONE: "None configured",
}


@dataclass(frozen=True)
class DiscoveredEVECredentials:
    """Structured summary of ESA EVE credentials discovered in the host environment."""

    found: bool
    auth_method: EVEAuthMethod
    base_url: str = DEFAULT_EVE_BASE_URL
    base_url_source: str = "default"
    credential_path: Path | None = None
    key_source: str | None = None
    masked_api_key: str | None = None
    env_vars: dict[str, str] = field(default_factory=dict)
    parse_error: str | None = None


@dataclass(frozen=True)
class EVEAccessCheckResult:
    """Outcome of checking whether EVE credentials provide live API access."""

    has_access: bool
    probe_mode: str  # "live_http" | "local_only" | "skipped"
    discovered: DiscoveredEVECredentials
    user_email: str | None = None
    rate_limit_group: str | None = None
    used_tokens: int | None = None
    max_tokens: int | None = None
    remaining_tokens: int | None = None
    error: str | None = None
    setup_written_path: Path | None = None


def needs_eve_access(components: Sequence[ContainerManifest]) -> bool:
    """Return ``True`` if any selected component requires ESA EVE API access."""
    for comp in components:
        if comp.name in _EVE_COMPONENT_NAMES:
            return True
        if "EVE_API_KEY" in comp.env_passthrough:
            return True
        if any(".config/eve" in m.host_path for m in comp.mounts):
            return True
    return False


def _clean_opt_str(value: Any) -> str | None:
    if isinstance(value, str):
        cleaned = value.strip()
        return cleaned or None
    return None


def _read_json_dict(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"Failed to read JSON from '{path}': {exc}"
    if not isinstance(loaded, dict):
        return None, f"Credential file '{path}' must contain a JSON object."
    return loaded, None


def _discover_eve_with_secret(
    *,
    home_dir: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> tuple[DiscoveredEVECredentials, str | None]:
    environ = env if env is not None else os.environ
    home = (home_dir or Path.home()).expanduser().resolve()
    cred_path = home / ".config" / "eve" / "credentials.json"

    active_env: dict[str, str] = {}
    env_key = environ.get("EVE_API_KEY", "").strip()
    env_url = environ.get("EVE_BASE_URL", "").strip()
    if env_key:
        active_env["EVE_API_KEY"] = mask_secret(env_key)
    if env_url:
        active_env["EVE_BASE_URL"] = env_url.rstrip("/")

    file_data: dict[str, Any] | None = None
    file_err: str | None = None
    if cred_path.is_file():
        file_data, file_err = _read_json_dict(cred_path)

    base_url = DEFAULT_EVE_BASE_URL
    base_url_source = "default"
    if env_url:
        base_url = env_url.rstrip("/")
        base_url_source = "EVE_BASE_URL"
    elif file_data is not None:
        file_url = _clean_opt_str(file_data.get("base_url"))
        if file_url:
            base_url = file_url.rstrip("/")
            base_url_source = str(cred_path)

    if env_key:
        return (
            DiscoveredEVECredentials(
                found=True,
                auth_method=EVEAuthMethod.ENV_API_KEY,
                base_url=base_url,
                base_url_source=base_url_source,
                credential_path=cred_path if cred_path.is_file() else None,
                key_source="EVE_API_KEY",
                masked_api_key=mask_secret(env_key),
                env_vars=active_env,
            ),
            env_key,
        )

    if cred_path.is_file():
        if file_err is not None or file_data is None:
            return (
                DiscoveredEVECredentials(
                    found=True,
                    auth_method=EVEAuthMethod.CREDENTIALS_FILE,
                    base_url=base_url,
                    base_url_source=base_url_source,
                    credential_path=cred_path,
                    env_vars=active_env,
                    parse_error=file_err,
                ),
                None,
            )
        file_key = _clean_opt_str(file_data.get("api_key"))
        if file_key:
            return (
                DiscoveredEVECredentials(
                    found=True,
                    auth_method=EVEAuthMethod.CREDENTIALS_FILE,
                    base_url=base_url,
                    base_url_source=base_url_source,
                    credential_path=cred_path,
                    key_source=str(cred_path),
                    masked_api_key=mask_secret(file_key),
                    env_vars=active_env,
                ),
                file_key,
            )
        return (
            DiscoveredEVECredentials(
                found=True,
                auth_method=EVEAuthMethod.CREDENTIALS_FILE,
                base_url=base_url,
                base_url_source=base_url_source,
                credential_path=cred_path,
                env_vars=active_env,
                parse_error=f"Credential file '{cred_path}' is missing a non-empty 'api_key'.",
            ),
            None,
        )

    return (
        DiscoveredEVECredentials(
            found=False,
            auth_method=EVEAuthMethod.NONE,
            base_url=base_url,
            base_url_source=base_url_source,
            env_vars=active_env,
        ),
        None,
    )


def discover_eve_credentials(
    *,
    home_dir: Path | None = None,
    env: Mapping[str, str] | None = None,
) -> DiscoveredEVECredentials:
    """Inspect host environment and ``~/.config/eve/credentials.json`` for EVE credentials."""
    discovered, _ = _discover_eve_with_secret(home_dir=home_dir, env=env)
    return discovered


def format_eve_credentials(
    creds: DiscoveredEVECredentials,
    *,
    result: EVEAccessCheckResult | None = None,
) -> str:
    """Format discovered ESA EVE credentials cleanly for terminal display (key redacted)."""
    lines: list[str] = [
        f"  Auth method : {_EVE_AUTH_LABELS[creds.auth_method]}",
        f"  API base    : {creds.base_url} (from {creds.base_url_source})",
    ]
    if creds.credential_path is not None:
        lines.append(f"  File path   : {creds.credential_path}")
    if creds.masked_api_key:
        lines.append(f"  API key     : {creds.masked_api_key}")
    if result is not None and result.user_email:
        lines.append(f"  Account     : {result.user_email}")
    if result is not None and result.rate_limit_group:
        if result.max_tokens is not None and result.used_tokens is not None:
            rem = (
                f", {result.remaining_tokens:,} remaining"
                if result.remaining_tokens is not None
                else ""
            )
            lines.append(
                f"  Token quota : {result.used_tokens:,} / {result.max_tokens:,} "
                f"(plan: {result.rate_limit_group}{rem})"
            )
        else:
            lines.append(f"  Plan        : {result.rate_limit_group}")
    if creds.env_vars:
        env_summary = ", ".join(f"{k}={v}" for k, v in sorted(creds.env_vars.items()))
        lines.append(f"  Env vars    : {env_summary}")
    if creds.parse_error:
        lines.append(f"  Parse error : {creds.parse_error}")
    return "\n".join(lines)


def _default_http_get(
    url: str,
    headers: Mapping[str, str],
    timeout: int,
) -> tuple[int, str]:
    req = urllib.request.Request(url, headers=dict(headers), method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(resp.status), resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        return int(exc.code), body


def probe_eve_access(
    *,
    home_dir: Path | None = None,
    env: Mapping[str, str] | None = None,
    dry_run: bool = False,
    timeout: int = 15,
    http_get: HttpGetFn | None = None,
) -> EVEAccessCheckResult:
    """Verify ESA EVE API access via local inspection plus live ``GET /users/me`` probe."""
    discovered, raw_key = _discover_eve_with_secret(home_dir=home_dir, env=env)

    if discovered.parse_error:
        return EVEAccessCheckResult(
            has_access=False,
            probe_mode="local_only",
            discovered=discovered,
            error=discovered.parse_error,
        )

    if not discovered.found or not raw_key:
        return EVEAccessCheckResult(
            has_access=False,
            probe_mode="local_only",
            discovered=discovered,
            error=(
                "No ESA EVE API key found in EVE_API_KEY or ~/.config/eve/credentials.json."
            ),
        )

    if dry_run:
        return EVEAccessCheckResult(
            has_access=True,
            probe_mode="local_only",
            discovered=discovered,
        )

    getter = http_get if http_get is not None else _default_http_get
    headers = {
        "Accept": "application/json",
        "Authorization": f"Bearer {raw_key}",
        "User-Agent": "geostars-installer/1.0",
    }

    try:
        status, body = getter(f"{discovered.base_url}/users/me", headers, timeout)
    except Exception as exc:
        return EVEAccessCheckResult(
            has_access=False,
            probe_mode="live_http",
            discovered=discovered,
            error=f"Could not reach EVE API at {discovered.base_url}: {exc}",
        )

    if status != 200:
        detail = body.strip()
        with contextlib.suppress(json.JSONDecodeError):
            parsed = json.loads(body)
            if isinstance(parsed, dict) and parsed.get("detail"):
                detail = str(parsed["detail"])
        return EVEAccessCheckResult(
            has_access=False,
            probe_mode="live_http",
            discovered=discovered,
            error=f"EVE API rejected credentials (HTTP {status}): {detail or 'unauthorized'}",
        )

    user_email: str | None = None
    with contextlib.suppress(json.JSONDecodeError):
        me_data = json.loads(body)
        if isinstance(me_data, dict):
            user_email = _clean_opt_str(me_data.get("email"))

    rate_group: str | None = None
    used_tokens: int | None = None
    max_tokens: int | None = None
    remaining_tokens: int | None = None
    with contextlib.suppress(Exception):
        u_status, u_body = getter(f"{discovered.base_url}/users/me/token-usage", headers, timeout)
        if u_status == 200:
            usage = json.loads(u_body)
            if isinstance(usage, dict):
                rate_group = _clean_opt_str(usage.get("rate_limit_group"))
                if isinstance(usage.get("used_tokens"), int):
                    used_tokens = usage["used_tokens"]
                if isinstance(usage.get("max_tokens"), int):
                    max_tokens = usage["max_tokens"]
                if isinstance(usage.get("remaining_tokens"), int):
                    remaining_tokens = usage["remaining_tokens"]

    return EVEAccessCheckResult(
        has_access=True,
        probe_mode="live_http",
        discovered=discovered,
        user_email=user_email,
        rate_limit_group=rate_group,
        used_tokens=used_tokens,
        max_tokens=max_tokens,
        remaining_tokens=remaining_tokens,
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


def _atomic_write_private_json(path: Path, payload: Mapping[str, Any]) -> None:
    parent = path.parent
    if not parent.exists():
        parent.mkdir(parents=True, exist_ok=True)
        with contextlib.suppress(OSError):
            os.chmod(parent, 0o700)

    content = json.dumps(payload, indent=2) + "\n"
    fd, tmp_name = tempfile.mkstemp(dir=parent, prefix=".geostars_eve_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.chmod(tmp_name, 0o600)
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _validate_base_url(value: str) -> str | None:
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return "Enter a valid http:// or https:// URL (e.g., https://eve-chat.chat/api)."
    return None


def prompt_eve_credential_setup(
    *,
    home_dir: Path | None = None,
    existing: DiscoveredEVECredentials | None = None,
    input_fn: Callable[[str], str] | None = None,
    secret_input_fn: Callable[[str], str] | None = None,
    out: TextIO | None = None,
) -> Path | None:
    """Interactively guide the user through saving persistent global ESA EVE credentials."""
    stream = out if out is not None else sys.stderr
    read_fn = input_fn if input_fn is not None else input
    home = (home_dir or Path.home()).expanduser().resolve()
    target_path = home / ".config" / "eve" / "credentials.json"

    wants_help = _prompt_yes_no(
        "\nWould you like help setting up ESA EVE API credentials now?",
        read_fn,
        stream,
        default=False,
    )
    if not wants_help:
        stream.write(
            "[eve] Skipping ESA EVE credential setup. Re-run ./scripts/install.sh anytime to "
            "configure EVE access.\n"
        )
        return None

    stream.write(
        "\nHow to obtain an ESA Earth Virtual Expert (EVE) API key:\n"
        "  1. Open https://eve-chat.chat and sign up or sign in (open to everyone via\n"
        "     the EVE identity provider; confirm your email with the verification code).\n"
        "  2. Open the Profile menu -> Settings -> API keys.\n"
        "  3. Click 'Create key', choose a name and expiration (30, 90, 365 days, or none).\n"
        "  4. Copy the generated 'eve_...' key immediately (it is shown only once).\n"
        "     Default production API base URL: https://eve-chat.chat/api\n\n"
        "Enter each credential item below:\n"
    )

    default_url = existing.base_url if existing is not None else DEFAULT_EVE_BASE_URL
    base_url: str | None = None
    while base_url is None:
        raw_url = _read_line(f"  EVE API Base URL [default: {default_url}]: ", read_fn, stream)
        if raw_url is None:
            stream.write("[eve] Setup cancelled.\n")
            return None
        candidate_url = (raw_url or default_url).rstrip("/")
        url_err = _validate_base_url(candidate_url)
        if url_err is not None:
            stream.write(f"  {url_err}\n")
            continue
        base_url = candidate_url

    api_key: str | None = None
    while api_key is None:
        raw_key = _read_secret_line(
            "  EVE API Key (eve_...): ",
            input_fn=input_fn,
            secret_input_fn=secret_input_fn,
            stream=stream,
        )
        if raw_key is None:
            stream.write("[eve] Setup cancelled.\n")
            return None
        if not raw_key:
            stream.write("  EVE API Key is required. Enter your key (or Ctrl+C to cancel).\n")
            continue
        if not raw_key.startswith("eve_"):
            stream.write(
                "  Note: Official EVE API keys normally start with 'eve_'. Keeping entered value.\n"
            )
        api_key = raw_key

    payload = {
        "api_key": api_key,
        "base_url": base_url,
    }
    stream.write(f"\nTarget global credential file: {target_path} (permissions: 0600)\n")
    if target_path.exists():
        stream.write("  Note: This will overwrite the existing file at the path above.\n")
    stream.write(
        "  Fields to be written:\n"
        f"    base_url: {base_url}\n"
        f"    api_key : {mask_secret(api_key)}\n"
    )

    confirmed = _prompt_yes_no(
        f"Write these credentials to {target_path}?",
        read_fn,
        stream,
        default=False,
    )
    if not confirmed:
        stream.write("[eve] Cancelled — no credential file was written.\n")
        return None

    _atomic_write_private_json(target_path, payload)
    stream.write(f"[eve] Wrote global ESA EVE credentials -> {target_path} (mode 0600)\n")
    return target_path


def ensure_eve_access(
    *,
    components: Sequence[ContainerManifest],
    home_dir: Path | None = None,
    env: Mapping[str, str] | None = None,
    dry_run: bool = False,
    skip_check: bool = False,
    input_fn: Callable[[str], str] | None = None,
    secret_input_fn: Callable[[str], str] | None = None,
    probe_fn: Callable[..., EVEAccessCheckResult] | None = None,
    out: TextIO | None = None,
) -> EVEAccessCheckResult | None:
    """Check ESA EVE API access during installation and offer guided setup if needed."""
    if skip_check or not needs_eve_access(components):
        return None

    stream = out if out is not None else sys.stderr
    run_probe = probe_fn if probe_fn is not None else probe_eve_access

    stream.write("\n[eve] Checking ESA Earth Virtual Expert (EVE) API access...\n")
    result = run_probe(home_dir=home_dir, env=env, dry_run=dry_run)

    if result.has_access:
        mode_note = (
            "verified via live EVE /users/me check"
            if result.probe_mode == "live_http"
            else "existing local credentials detected (live API probe skipped)"
        )
        stream.write(f"[eve] ESA EVE API access is ready ({mode_note}).\n")
        stream.write("[eve] Existing EVE credentials:\n")
        stream.write(format_eve_credentials(result.discovered, result=result) + "\n")
        return result

    stream.write(f"[eve] ESA EVE API access check did not succeed: {result.error}\n")
    if result.discovered.found or result.discovered.env_vars:
        stream.write("[eve] Partial EVE credentials currently detected:\n")
        stream.write(format_eve_credentials(result.discovered) + "\n")

    if dry_run:
        stream.write("[dry-run] Skipping interactive ESA EVE credential setup.\n")
        return result

    written_path = prompt_eve_credential_setup(
        home_dir=home_dir,
        existing=result.discovered,
        input_fn=input_fn,
        secret_input_fn=secret_input_fn,
        out=stream,
    )
    if written_path is None:
        return result

    stream.write("[eve] Re-checking ESA EVE API access with the new credentials...\n")
    recheck = run_probe(home_dir=home_dir, env=env, dry_run=False)
    final_result = EVEAccessCheckResult(
        has_access=recheck.has_access,
        probe_mode=recheck.probe_mode,
        discovered=recheck.discovered,
        user_email=recheck.user_email,
        rate_limit_group=recheck.rate_limit_group,
        used_tokens=recheck.used_tokens,
        max_tokens=recheck.max_tokens,
        remaining_tokens=recheck.remaining_tokens,
        error=recheck.error,
        setup_written_path=written_path,
    )
    if final_result.has_access:
        stream.write("[eve] ESA EVE API access verified with your new credentials!\n")
        stream.write(format_eve_credentials(final_result.discovered, result=final_result) + "\n")
    else:
        stream.write(
            f"[eve] Credentials were saved to {written_path}, but live EVE verification "
            f"reported: {final_result.error}\n"
            "[eve] Double-check that your key is active at https://eve-chat.chat "
            "(Settings -> API keys).\n"
        )
    return final_result

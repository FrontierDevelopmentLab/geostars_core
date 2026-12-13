"""Unit tests for GEE access checking, credential discovery, and interactive setup wizard."""

from __future__ import annotations

import io
import json
import stat
import sys
from pathlib import Path
from typing import Any

import pytest

from geostars_core.installer import (
    ComponentKind,
    ContainerManifest,
    GEEAccessCheckResult,
    GEEAuthMethod,
    MountSpec,
    discover_gee_credentials,
    ensure_gee_access,
    format_gee_credentials,
    mask_secret,
    needs_gee_access,
    probe_gee_access,
    prompt_gee_credential_setup,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
for _rel in (
    "skills/geostars-gee-analysis/src",
    "mcp_servers/geostars-sanity/src",
):
    _src = REPO_ROOT / _rel
    if str(_src) not in sys.path:
        sys.path.insert(0, str(_src))

from geostars_gee_analysis import auth as gee_auth  # noqa: E402
from geostars_sanity_mcp import gee_client as sanity_gee_client  # noqa: E402


def _make_gee_manifest(tmp_path: Path, name: str = "geostars-gee-analysis") -> ContainerManifest:
    return ContainerManifest(
        kind=ComponentKind.SKILL,
        name=name,
        source_dir=tmp_path,
        image="geostars-skill-geostars-gee-analysis:latest",
        env_passthrough=("GEE_PROJECT",),
        mounts=(
            MountSpec(
                host_path="~/.config/earthengine",
                container_path="/root/.config/earthengine",
                read_only=True,
                optional=True,
            ),
        ),
    )


def _make_non_gee_manifest(tmp_path: Path) -> ContainerManifest:
    return ContainerManifest(
        kind=ComponentKind.SKILL,
        name="geostars-validation",
        source_dir=tmp_path,
        image="geostars-skill-geostars-validation:latest",
    )


def test_discover_gee_credentials_precedence_and_secret_redaction(tmp_path: Path) -> None:
    home = tmp_path / "home"
    ee_dir = home / ".config" / "earthengine"
    gcloud_dir = home / ".config" / "gcloud"
    ee_dir.mkdir(parents=True)
    gcloud_dir.mkdir(parents=True)

    # 1. Empty environment -> NONE
    none_creds = discover_gee_credentials(home_dir=home, env={})
    assert none_creds.found is False
    assert none_creds.auth_method == GEEAuthMethod.NONE
    assert none_creds.project is None

    # 2. gcloud ADC present
    adc_file = gcloud_dir / "application_default_credentials.json"
    adc_file.write_text(
        json.dumps(
            {
                "type": "authorized_user",
                "client_id": "12345.apps.googleusercontent.com",
                "client_secret": "GOCSPX-supersecretvalue9876",
                "refresh_token": "1//04abcdef1234567890xyz",
                "quota_project_id": "adc-project-1",
            }
        ),
        encoding="utf-8",
    )
    adc_creds = discover_gee_credentials(home_dir=home, env={})
    assert adc_creds.found is True
    assert adc_creds.auth_method == GEEAuthMethod.GCLOUD_ADC
    assert adc_creds.project == "adc-project-1"
    assert adc_creds.has_secret_material is True
    formatted_adc = format_gee_credentials(adc_creds)
    assert "adc-project-1" in formatted_adc
    assert "GOCSPX-supersecretvalue9876" not in formatted_adc
    assert "1//04abcdef1234567890xyz" not in formatted_adc
    assert "(redacted)" in formatted_adc

    # 3. Earth Engine OAuth credentials take precedence over gcloud ADC
    ee_cred_file = ee_dir / "credentials"
    ee_cred_file.write_text(
        json.dumps(
            {
                "refresh_token": "1//09earthengineTokenXYZ99",
                "project": "ee-oauth-project",
                "scopes": ["https://www.googleapis.com/auth/earthengine"],
            }
        ),
        encoding="utf-8",
    )
    oauth_creds = discover_gee_credentials(home_dir=home, env={})
    assert oauth_creds.auth_method == GEEAuthMethod.EARTHENGINE_OAUTH
    assert oauth_creds.project == "ee-oauth-project"
    assert oauth_creds.credential_path == ee_cred_file.resolve()

    # 4. Persistent service account takes precedence over OAuth credentials
    sa_file = ee_dir / "service_account.json"
    sa_file.write_text(
        json.dumps(
            {
                "type": "service_account",
                "project_id": "sa-file-project",
                "client_email": "bot@sa-file-project.iam.gserviceaccount.com",
                "private_key_id": "keyid-1234567890",
                "private_key": "-----BEGIN PRIVATE KEY-----\nFAKEKEY\n-----END PRIVATE KEY-----\n",
            }
        ),
        encoding="utf-8",
    )
    sa_creds = discover_gee_credentials(home_dir=home, env={})
    assert sa_creds.auth_method == GEEAuthMethod.SERVICE_ACCOUNT_FILE
    assert sa_creds.project == "sa-file-project"
    assert sa_creds.account == "bot@sa-file-project.iam.gserviceaccount.com"
    assert mask_secret("-----BEGIN PRIVATE KEY-----\nABC\n-----END PRIVATE KEY-----") == (
        "[PEM private key present, redacted]"
    )

    # 5. Explicit env key file + GEE_PROJECT override everything
    env_key = tmp_path / "env_sa.json"
    env_key.write_text(
        json.dumps(
            {
                "type": "service_account",
                "project_id": "env-file-project",
                "client_email": "envbot@env-file-project.iam.gserviceaccount.com",
                "private_key": "-----BEGIN PRIVATE KEY-----\nENVKEY\n-----END PRIVATE KEY-----\n",
            }
        ),
        encoding="utf-8",
    )
    env_creds = discover_gee_credentials(
        home_dir=home,
        env={
            "GOOGLE_APPLICATION_CREDENTIALS": str(env_key),
            "GEE_PROJECT": "override-project",
        },
    )
    assert env_creds.auth_method == GEEAuthMethod.SERVICE_ACCOUNT_ENV
    assert env_creds.project == "override-project"
    assert env_creds.project_source == "GEE_PROJECT"


def test_ensure_gee_access_reports_existing_credentials_without_prompting(tmp_path: Path) -> None:
    home = tmp_path / "home"
    ee_dir = home / ".config" / "earthengine"
    ee_dir.mkdir(parents=True)
    (ee_dir / "credentials").write_text(
        json.dumps({"refresh_token": "1//09verifiedToken12345", "project": "live-gee-proj"}),
        encoding="utf-8",
    )

    # Non-GEE component skips check entirely
    assert needs_gee_access([_make_non_gee_manifest(tmp_path)]) is False
    assert (
        ensure_gee_access(components=[_make_non_gee_manifest(tmp_path)], home_dir=home) is None
    )

    def _fail_if_prompted(_: str) -> str:
        raise AssertionError("Should not prompt when GEE access already works!")

    def _live_ok(**kwargs: Any) -> GEEAccessCheckResult:
        disc = discover_gee_credentials(home_dir=kwargs["home_dir"], env=kwargs["env"])
        return GEEAccessCheckResult(
            has_access=True,
            probe_mode="docker_live",
            discovered=disc,
            verified_project="live-gee-proj",
        )

    out = io.StringIO()
    res = ensure_gee_access(
        components=[_make_gee_manifest(tmp_path)],
        home_dir=home,
        env={},
        input_fn=_fail_if_prompted,
        probe_fn=_live_ok,
        out=out,
    )
    assert res is not None
    assert res.has_access is True
    text = out.getvalue()
    assert "Google Earth Engine access is ready" in text
    assert "Existing GEE credentials:" in text
    assert "live-gee-proj" in text
    assert "1//09verifiedToken12345" not in text
    assert "(redacted)" in text


def test_interactive_gee_setup_wizard_oauth_decline_and_confirm(tmp_path: Path) -> None:
    home = tmp_path / "home"
    home.mkdir()

    # 1. User says "no" to help -> no file written
    out_no = io.StringIO()
    answers_no = iter(["n"])
    written_no = prompt_gee_credential_setup(
        home_dir=home,
        input_fn=lambda _: next(answers_no),
        out=out_no,
    )
    assert written_no is None
    assert not (home / ".config" / "earthengine" / "credentials").exists()

    # 2. User says "yes", enters OAuth fields, but declines final confirmation ("n")
    out_cancel = io.StringIO()
    answers_cancel = iter(["y", "1", "my-gee-proj", "1//04refreshTokenSecret99", "", "n"])
    written_cancel = prompt_gee_credential_setup(
        home_dir=home,
        input_fn=lambda _: next(answers_cancel),
        out=out_cancel,
    )
    assert written_cancel is None
    assert "How to obtain Earth Engine User OAuth credentials" in out_cancel.getvalue()
    assert "Write these credentials to" in out_cancel.getvalue()
    assert not (home / ".config" / "earthengine" / "credentials").exists()

    # 3. Full ensure_gee_access flow: initially fails -> wizard writes OAuth file -> re-probe passes
    probe_calls: list[bool] = []

    def _dynamic_probe(**kwargs: Any) -> GEEAccessCheckResult:
        disc = discover_gee_credentials(home_dir=kwargs["home_dir"], env=kwargs["env"])
        ok = disc.found and disc.has_secret_material and bool(disc.project)
        probe_calls.append(ok)
        return GEEAccessCheckResult(
            has_access=ok,
            probe_mode="docker_live",
            discovered=disc,
            verified_project=disc.project if ok else None,
            error=None if ok else "No credentials found.",
        )

    out_ok = io.StringIO()
    answers_ok = iter(["y", "1", "my-new-gee-project", "1//04brandNewToken1234", "", "y"])
    res = ensure_gee_access(
        components=[_make_gee_manifest(tmp_path)],
        home_dir=home,
        env={},
        input_fn=lambda _: next(answers_ok),
        probe_fn=_dynamic_probe,
        out=out_ok,
    )
    assert res is not None
    assert res.has_access is True
    assert probe_calls == [False, True]
    cred_path = home / ".config" / "earthengine" / "credentials"
    assert res.setup_written_path == cred_path.resolve()
    assert cred_path.is_file()
    assert stat.S_IMODE(cred_path.stat().st_mode) == 0o600
    saved = json.loads(cred_path.read_text(encoding="utf-8"))
    assert saved["project"] == "my-new-gee-project"
    assert saved["refresh_token"] == "1//04brandNewToken1234"
    assert "https://www.googleapis.com/auth/earthengine" in saved["scopes"]
    assert "verified with your new credentials" in out_ok.getvalue()


def test_interactive_gee_setup_wizard_service_account_and_adc(tmp_path: Path) -> None:
    home_sa = tmp_path / "home_sa"
    home_sa.mkdir()

    # Service Account wizard with escaped single-line PEM
    pem_escaped = "-----BEGIN PRIVATE KEY-----\\nMIIFAKEBODY\\n-----END PRIVATE KEY-----\\n"
    answers_sa = iter(
        [
            "y",
            "2",
            "sa-proj-42",
            "invalid-email",  # rejected by validator
            "gee@sa-proj-42.iam.gserviceaccount.com",
            "key-id-abc",
            pem_escaped,
            "10987654321",
            "y",
        ]
    )
    out_sa = io.StringIO()
    sa_path = prompt_gee_credential_setup(
        home_dir=home_sa,
        input_fn=lambda _: next(answers_sa),
        out=out_sa,
    )
    assert sa_path == (home_sa / ".config" / "earthengine" / "service_account.json").resolve()
    assert sa_path.is_file()
    assert stat.S_IMODE(sa_path.stat().st_mode) == 0o600
    sa_data = json.loads(sa_path.read_text(encoding="utf-8"))
    assert sa_data["type"] == "service_account"
    assert sa_data["project_id"] == "sa-proj-42"
    assert sa_data["client_email"] == "gee@sa-proj-42.iam.gserviceaccount.com"
    assert sa_data["private_key"].startswith("-----BEGIN PRIVATE KEY-----\nMIIFAKEBODY\n")
    assert "Enter a valid service account email." in out_sa.getvalue()

    # Google Cloud ADC wizard
    home_adc = tmp_path / "home_adc"
    home_adc.mkdir()
    answers_adc = iter(
        [
            "y",
            "3",
            "adc-quota-proj",
            "99999.apps.googleusercontent.com",
            "GOCSPX-adcsecret9999",
            "1//04adcRefreshToken888",
            "y",
        ]
    )
    out_adc = io.StringIO()
    adc_path = prompt_gee_credential_setup(
        home_dir=home_adc,
        input_fn=lambda _: next(answers_adc),
        out=out_adc,
    )
    expected_adc = (
        home_adc / ".config" / "gcloud" / "application_default_credentials.json"
    ).resolve()
    assert adc_path == expected_adc
    assert adc_path.is_file()
    assert stat.S_IMODE(adc_path.stat().st_mode) == 0o600
    adc_data = json.loads(adc_path.read_text(encoding="utf-8"))
    assert adc_data["type"] == "authorized_user"
    assert adc_data["quota_project_id"] == "adc-quota-proj"
    assert adc_data["client_id"] == "99999.apps.googleusercontent.com"
    assert adc_data["client_secret"] == "GOCSPX-adcsecret9999"
    assert adc_data["refresh_token"] == "1//04adcRefreshToken888"

    # Dry-run probe validates locally without calling Docker
    dry_res = probe_gee_access(home_dir=home_adc, env={}, dry_run=True)
    assert dry_res.has_access is True
    assert dry_res.probe_mode == "local_only"
    assert dry_res.verified_project == "adc-quota-proj"


def test_containers_load_persistent_service_account_level_2_5(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_home = tmp_path / "fake_home"
    ee_dir = fake_home / ".config" / "earthengine"
    ee_dir.mkdir(parents=True)
    sa_file = ee_dir / "service_account.json"
    sa_file.write_text(
        json.dumps(
            {
                "type": "service_account",
                "project_id": "persisted-sa-proj",
                "client_email": "runner@persisted-sa-proj.iam.gserviceaccount.com",
                "private_key": "-----BEGIN PRIVATE KEY-----\nFAKE\n-----END PRIVATE KEY-----\n",
            }
        ),
        encoding="utf-8",
    )

    monkeypatch.setenv("HOME", str(fake_home))
    for var in (
        "GEE_PROJECT",
        "EARTHENGINE_PROJECT",
        "GEE_SERVICE_ACCOUNT",
        "EE_SERVICE_ACCOUNT",
        "GEE_PRIVATE_KEY_PATH",
        "GOOGLE_APPLICATION_CREDENTIALS",
    ):
        monkeypatch.delenv(var, raising=False)

    calls: list[tuple[Any, str | None]] = []

    class FakeEE:
        def ServiceAccountCredentials(self, email: str, key_file: str) -> tuple[str, str]:
            return (email, key_file)

        def Initialize(self, credentials: Any = None, project: str | None = None) -> None:
            calls.append((credentials, project))

    # 1. geostars-gee-analysis auth.py
    gee_auth.reset_gee_init_state()
    proj1 = gee_auth.initialize_gee(force=True, ee_module=FakeEE())
    assert proj1 == "persisted-sa-proj"
    assert calls[-1] == (
        ("runner@persisted-sa-proj.iam.gserviceaccount.com", str(sa_file)),
        "persisted-sa-proj",
    )

    # 2. geostars-sanity gee_client.py
    sanity_gee_client.reset_gee_init_state()
    proj2 = sanity_gee_client.initialize_gee_headless(ee_module=FakeEE())
    assert proj2 == "persisted-sa-proj"
    assert calls[-1] == (
        ("runner@persisted-sa-proj.iam.gserviceaccount.com", str(sa_file)),
        "persisted-sa-proj",
    )

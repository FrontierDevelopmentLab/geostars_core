"""Unit tests for the ``geostars-eve`` MCP server and installer EVE setup wizard."""

from __future__ import annotations

import io
import json
import stat
import sys
from pathlib import Path
from typing import Any

import httpx
import pytest

from geostars_core.installer import (
    ComponentKind,
    ContainerManifest,
    EVEAccessCheckResult,
    EVEAuthMethod,
    MountSpec,
    discover_eve_credentials,
    ensure_eve_access,
    format_eve_credentials,
    load_container_manifest,
    needs_eve_access,
    probe_eve_access,
    prompt_eve_credential_setup,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
_EVE_SRC = REPO_ROOT / "mcp_servers" / "geostars-eve" / "src"
if str(_EVE_SRC) not in sys.path:
    sys.path.insert(0, str(_EVE_SRC))

from geostars_eve_mcp.client import EVEAuthError, EVEClient  # noqa: E402
from geostars_eve_mcp.config import (  # noqa: E402
    DEFAULT_EVE_BASE_URL,
    EVEConfig,
    resolve_eve_config,
)
from geostars_eve_mcp.logic import (  # noqa: E402
    check_account,
    check_health,
    list_collections,
    list_mcp_servers,
    list_models,
    query_eve_agentic,
    query_eve_llm,
    query_eve_rag,
    retrieve_passages,
)
from geostars_eve_mcp.server import server as eve_mcp_server  # noqa: E402


def test_geostars_eve_manifest_and_zero_gee_references() -> None:
    eve_dir = REPO_ROOT / "mcp_servers" / "geostars-eve"
    manifest = load_container_manifest(eve_dir, expected_kind=ComponentKind.MCP_SERVER)
    assert manifest.kind == ComponentKind.MCP_SERVER
    assert manifest.name == "geostars-eve"
    assert manifest.image == "geostars-mcp-geostars-eve:latest"
    assert manifest.network == "bridge"
    assert "EVE_API_KEY" in manifest.env_passthrough
    assert "EVE_BASE_URL" in manifest.env_passthrough
    assert any(m.host_path == "~/.config/eve" and m.read_only for m in manifest.mounts)

    forbidden_tokens = ("earthengine", "GEE_", "gee_", "Google Earth Engine")
    for path in eve_dir.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            text = path.read_text(encoding="utf-8")
            for tok in forbidden_tokens:
                assert tok not in text, f"Unexpected GEE token {tok!r} in {path}"


def test_resolve_eve_config_precedence(tmp_path: Path) -> None:
    home = tmp_path / "home"
    eve_dir = home / ".config" / "eve"
    eve_dir.mkdir(parents=True)

    # 1. Defaults when nothing configured
    cfg_none = resolve_eve_config(home_dir=home, env={})
    assert cfg_none.base_url == DEFAULT_EVE_BASE_URL
    assert cfg_none.api_key is None

    # 2. Persistent ~/.config/eve/credentials.json
    cred_file = eve_dir / "credentials.json"
    cred_file.write_text(
        json.dumps(
            {
                "api_key": "eve_file_secret_12345",
                "base_url": "https://staging.eve-chat.chat/api/",
            }
        ),
        encoding="utf-8",
    )
    cfg_file = resolve_eve_config(home_dir=home, env={})
    assert cfg_file.api_key == "eve_file_secret_12345"
    assert cfg_file.base_url == "https://staging.eve-chat.chat/api"
    assert cfg_file.key_source == str(cred_file.resolve())

    # 3. Environment overrides file
    cfg_env = resolve_eve_config(
        home_dir=home,
        env={
            "EVE_API_KEY": "eve_env_secret_99999",
            "EVE_BASE_URL": "https://eve-chat.chat/api/",
        },
    )
    assert cfg_env.api_key == "eve_env_secret_99999"
    assert cfg_env.base_url == "https://eve-chat.chat/api"
    assert cfg_env.key_source == "EVE_API_KEY"

    # 4. Explicit arguments override env
    cfg_arg = resolve_eve_config(
        api_key="eve_arg_secret_00000",
        base_url="https://custom.example/api",
        home_dir=home,
        env={"EVE_API_KEY": "eve_env_secret_99999"},
    )
    assert cfg_arg.api_key == "eve_arg_secret_00000"
    assert cfg_arg.base_url == "https://custom.example/api"
    assert cfg_arg.key_source == "argument"


async def test_eve_client_and_all_seven_logic_operations() -> None:
    deleted_convs: list[str] = []
    seen_requests: list[tuple[str, str, str | None]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        auth_hdr = request.headers.get("Authorization")
        seen_requests.append((request.method, path, auth_hdr))

        if request.method == "GET" and path == "/api/health":
            return httpx.Response(200, json={"status": "healthy", "version": "v1.9.1"})

        if request.method == "GET" and path == "/api/collections/public":
            return httpx.Response(
                200,
                json={
                    "data": [
                        {"id": "esa-rag", "name": "ESA EO Knowledge Base"},
                        {"id": "Wiley AI Gateway", "name": "Wiley AI Gateway"},
                    ],
                    "meta": {"total": 2},
                },
            )

        if auth_hdr != "Bearer eve_test_token_12345":
            return httpx.Response(401, json={"detail": "Invalid API key"})

        if request.method == "GET" and path == "/api/users/me":
            return httpx.Response(200, json={"id": "u-1", "email": "scientist@esa.int"})

        if request.method == "GET" and path == "/api/users/me/token-usage":
            return httpx.Response(
                200,
                json={
                    "rate_limit_group": "free",
                    "used_tokens": 1200,
                    "max_tokens": 500000,
                    "remaining_tokens": 498800,
                },
            )

        if request.method == "POST" and path == "/api/retrieve":
            body = json.loads(request.content.decode())
            return httpx.Response(
                200,
                json={
                    "passages": [
                        {
                            "text": "Sentinel-2 MSI provides 10m visible and NIR bands.",
                            "source": "ESA EO Knowledge Base",
                            "score": 0.91,
                        }
                    ],
                    "echo_k": body["k"],
                    "echo_collections": body["public_collections"],
                },
            )

        if request.method == "POST" and path == "/api/conversations":
            return httpx.Response(200, json={"id": "conv-abc"})

        if request.method == "GET" and path == "/api/mcp-servers":
            return httpx.Response(
                200,
                json={
                    "data": [{"id": "s1", "name": "effis"}, {"id": "s2", "name": "gdacs"}],
                    "meta": {"total": 2},
                },
            )

        if request.method == "GET" and path == "/api/models":
            return httpx.Response(
                200,
                json={
                    "platform": [
                        {"id": "eve-instruct", "llm_type": "eve_jsc"},
                        {"id": "mistral-small-latest", "llm_type": "fallback"},
                        {"id": "jsc-mistral-large", "llm_type": "jsc_large"},
                    ],
                    "providers": [],
                    "custom": [],
                },
            )

        if (
            request.method == "POST"
            and path == "/api/conversations/conv-abc/stream-generate-agentic"
        ):
            body = json.loads(request.content.decode())
            if body.get("public_mcp_servers") == [] and body.get("public_collections") == []:
                sse_body = (
                    'data: {"type": "token", "content": "Pure LLM reply from '
                    + str(body.get("llm_type"))
                    + '."}\n'
                    'data: {"type": "final", "trace_id": "tr-llm-0", '
                    '"latencies": {"total_ms": 210}}\n'
                )
            elif body.get("public_mcp_servers") == ["eve_retrieval"]:
                sse_body = (
                    'data: {"type": "token", "content": "Sentinel-2 "}\n'
                    'data: {"type": "token", "content": "has 13 spectral bands."}\n'
                    'data: {"type": "final", '
                    '"latencies": {"total_ms": 420}, '
                    '"trace_id": "tr-rag-1", '
                    '"trace": [{"node": "agent", "tool": "eve_retrieval_retrieve"}], '
                    '"citations": [{"id": 1, "title": "ESA Handbook"}], '
                    '"sources_retrieved": [{"title": "ESA Handbook", "score": 0.93}], '
                    '"usage": [{"input_tokens": 200, "output_tokens": 40}]}\n'
                )
            else:
                sse_body = (
                    'data: {"type": "tool_call", "name": "effis", "args": {"country": "GR"}}\n'
                    'data: {"type": "tool_result", "name": "effis", "result": {"area_ha": 420}}\n'
                    'data: {"type": "token", "content": "EFFIS mapped 420 ha."}\n'
                    'data: {"type": "final", '
                    '"latencies": {"total_ms": 1150}, '
                    '"trace_id": "tr-agentic-2", '
                    '"trace": [{"node": "tools", "name": "effis_summary"}], '
                    '"citations": [{"id": 1, "source": "EFFIS"}], '
                    '"artifact_ids": ["art-42"], '
                    '"usage": [{"input_tokens": 510, "output_tokens": 95}]}\n'
                )
            return httpx.Response(
                200,
                content=sse_body.encode("utf-8"),
                headers={"Content-Type": "text/event-stream"},
            )

        if request.method == "POST" and path == "/api/conversations/conv-abc/generate-agentic":
            body = json.loads(request.content.decode())
            assert body.get("public_mcp_servers") == ["eve_retrieval"]
            return httpx.Response(
                200,
                json={
                    "answer": "Non-streaming Sentinel-2 answer.",
                    "sources_retrieved": [{"title": "ESA MSI Guide"}],
                    "citations": [{"id": 1, "title": "ESA MSI Guide"}],
                    "trace_id": "tr-sync-3",
                    "trace": [{"node": "agent"}],
                    "latencies": {"total_ms": 300},
                },
            )

        if request.method == "DELETE" and path == "/api/conversations/conv-abc":
            deleted_convs.append("conv-abc")
            return httpx.Response(204)

        return httpx.Response(404, json={"detail": f"Unhandled {request.method} {path}"})

    transport = httpx.MockTransport(handler)
    cfg = EVEConfig(base_url="https://eve-chat.chat/api", api_key="eve_test_token_12345")
    async with EVEClient(cfg, transport=transport) as client:
        health = await check_health(client=client)
        assert health["ok"] is True
        assert health["health"]["version"] == "v1.9.1"

        cols = await list_collections(client=client)
        assert cols["count"] == 2
        assert cols["collections"][0]["name"] == "ESA EO Knowledge Base"

        acct = await check_account(client=client)
        assert acct["authenticated"] is True
        assert acct["user"]["email"] == "scientist@esa.int"
        assert acct["token_usage"]["remaining_tokens"] == 498800

        passages = await retrieve_passages(
            "Sentinel-2 MSI spatial resolution",
            collections="ESA EO Knowledge Base, Wiley AI Gateway",
            k=4,
            client=client,
        )
        assert passages["ok"] is True
        assert passages["result"]["echo_k"] == 4
        assert passages["result"]["echo_collections"] == [
            "ESA EO Knowledge Base",
            "Wiley AI Gateway",
        ]

        rag = await query_eve_rag("How many bands does Sentinel-2 have?", client=client)
        assert rag["ok"] is True
        assert rag["answer"] == "Sentinel-2 has 13 spectral bands."
        assert rag["public_mcp_servers"] == ["eve_retrieval"]
        assert rag["sources"] == [{"title": "ESA Handbook", "score": 0.93}]
        assert rag["citations"] == [{"id": 1, "title": "ESA Handbook"}]
        assert rag["trace_id"] == "tr-rag-1"
        assert rag["trace"] == [{"node": "agent", "tool": "eve_retrieval_retrieve"}]
        assert rag["latencies"] == {"total_ms": 420}
        assert rag["usage"] == [{"input_tokens": 200, "output_tokens": 40}]
        assert rag["conversation_id"] == "conv-abc"

        rag_sync = await query_eve_rag(
            "How many bands does Sentinel-2 have?",
            stream=False,
            client=client,
        )
        assert rag_sync["ok"] is True
        assert rag_sync["answer"] == "Non-streaming Sentinel-2 answer."
        assert rag_sync["sources"] == [{"title": "ESA MSI Guide"}]
        assert rag_sync["trace_id"] == "tr-sync-3"
        assert rag_sync["trace"] == [{"node": "agent"}]

        servers = await list_mcp_servers(client=client)
        assert servers["count"] == 2
        assert [s["name"] for s in servers["mcp_servers"]] == ["effis", "gdacs"]

        models_res = await list_models(client=client)
        assert models_res["ok"] is True
        assert models_res["platform_count"] == 3

        llm_res = await query_eve_llm("What is Sentinel-2?", llm_type="eve_jsc", client=client)
        assert llm_res["ok"] is True
        assert llm_res["answer"] == "Pure LLM reply from eve_jsc."
        assert llm_res["public_mcp_servers"] == []
        assert llm_res["public_collections"] == []
        assert llm_res["trace_id"] == "tr-llm-0"

        agentic = await query_eve_agentic(
            "Wildfire burnt area in Greece?",
            mcp_servers="effis,gdacs",
            client=client,
        )
        assert agentic["ok"] is True
        assert agentic["answer"] == "EFFIS mapped 420 ha."
        assert len(agentic["tool_calls"]) == 1
        assert len(agentic["tool_results"]) == 1
        assert agentic["trace_id"] == "tr-agentic-2"
        assert agentic["trace"] == [{"node": "tools", "name": "effis_summary"}]
        assert agentic["citations"] == [{"id": 1, "source": "EFFIS"}]
        assert agentic["sources"] == [{"id": 1, "source": "EFFIS"}]
        assert agentic["artifact_ids"] == ["art-42"]
        assert agentic["latencies"] == {"total_ms": 1150}
        assert agentic["usage"] == [{"input_tokens": 510, "output_tokens": 95}]

    # All four RAG/LLM/agentic calls cleaned up their temporary conversations
    assert len(deleted_convs) == 4
    # Deprecated /stream_messages route is never called
    assert all("stream_messages" not in path for _, path, _ in seen_requests)
    # Unauthenticated endpoints did not send Authorization header
    health_req = next(r for r in seen_requests if r[1] == "/api/health")
    assert health_req[2] is None

    # Missing API key raises clear EVEAuthError
    no_key_client = EVEClient(
        EVEConfig(base_url="https://eve-chat.chat/api", api_key=None),
        transport=transport,
    )
    async with no_key_client:
        with pytest.raises(EVEAuthError, match="EVE API key is required"):
            await check_account(client=no_key_client)

    # All 9 tools are registered on the MCP server instance
    tools = await eve_mcp_server.list_tools()
    tool_names = {t.name for t in tools}
    assert tool_names == {
        "check_eve_health",
        "check_eve_account",
        "list_eve_collections",
        "retrieve_eve_passages",
        "query_eve",
        "list_eve_mcp_servers",
        "list_eve_models",
        "query_eve_llm",
        "query_eve_agentic",
    }


def test_installer_eve_discovery_probe_and_setup_wizard(tmp_path: Path) -> None:
    home = tmp_path / "home"
    home.mkdir()

    eve_manifest = ContainerManifest(
        kind=ComponentKind.MCP_SERVER,
        name="geostars-eve",
        source_dir=tmp_path,
        image="geostars-mcp-geostars-eve:latest",
        env_passthrough=("EVE_API_KEY", "EVE_BASE_URL"),
        mounts=(
            MountSpec(
                host_path="~/.config/eve",
                container_path="/root/.config/eve",
                read_only=True,
                optional=True,
            ),
        ),
    )
    other_manifest = ContainerManifest(
        kind=ComponentKind.MCP_SERVER,
        name="geostars-integrity",
        source_dir=tmp_path,
        image="geostars-mcp-geostars-integrity:latest",
    )
    assert needs_eve_access([eve_manifest]) is True
    assert needs_eve_access([other_manifest]) is False
    assert ensure_eve_access(components=[other_manifest], home_dir=home, env={}) is None

    # 1. Empty home -> NONE
    none_creds = discover_eve_credentials(home_dir=home, env={})
    assert none_creds.found is False
    assert none_creds.auth_method == EVEAuthMethod.NONE

    # 2. Decline setup ("n") -> no file written
    out_no = io.StringIO()
    ans_no = iter(["n"])
    assert (
        prompt_eve_credential_setup(
            home_dir=home,
            input_fn=lambda _: next(ans_no),
            out=out_no,
        )
        is None
    )
    assert not (home / ".config" / "eve" / "credentials.json").exists()

    # 3. Decline final confirmation ("n") -> no file written
    out_cancel = io.StringIO()
    ans_cancel = iter(["y", "", "eve_secret_key_abcdef1234", "n"])
    assert (
        prompt_eve_credential_setup(
            home_dir=home,
            input_fn=lambda _: next(ans_cancel),
            out=out_cancel,
        )
        is None
    )
    assert "How to obtain an ESA Earth Virtual Expert (EVE) API key" in out_cancel.getvalue()
    assert "eve_secret_key_abcdef1234" not in out_cancel.getvalue()
    assert not (home / ".config" / "eve" / "credentials.json").exists()

    # 4. Full ensure_eve_access flow: initially fails -> wizard writes 0600 file -> live re-probe ok
    def fake_http_get(url: str, headers: Any, timeout: int) -> tuple[int, str]:
        if headers.get("Authorization") != "Bearer eve_verified_key_987654":
            return 401, json.dumps({"detail": "Invalid API key"})
        if url.endswith("/users/me"):
            return 200, json.dumps({"id": "u42", "email": "eo.user@esa.int"})
        if url.endswith("/users/me/token-usage"):
            return 200, json.dumps(
                {
                    "rate_limit_group": "free",
                    "used_tokens": 5000,
                    "max_tokens": 500000,
                    "remaining_tokens": 495000,
                }
            )
        return 404, "{}"

    def _probe(**kwargs: Any) -> EVEAccessCheckResult:
        return probe_eve_access(
            home_dir=kwargs["home_dir"],
            env=kwargs["env"],
            dry_run=kwargs["dry_run"],
            http_get=fake_http_get,
        )

    out_setup = io.StringIO()
    ans_ok = iter(["y", "not-a-url", "", "eve_verified_key_987654", "y"])
    res = ensure_eve_access(
        components=[eve_manifest],
        home_dir=home,
        env={},
        input_fn=lambda _: next(ans_ok),
        probe_fn=_probe,
        out=out_setup,
    )
    assert res is not None
    assert res.has_access is True
    assert res.probe_mode == "live_http"
    assert res.user_email == "eo.user@esa.int"
    assert res.remaining_tokens == 495000

    cred_path = (home / ".config" / "eve" / "credentials.json").resolve()
    assert res.setup_written_path == cred_path
    assert cred_path.is_file()
    assert stat.S_IMODE(cred_path.stat().st_mode) == 0o600
    saved = json.loads(cred_path.read_text(encoding="utf-8"))
    assert saved == {
        "api_key": "eve_verified_key_987654",
        "base_url": DEFAULT_EVE_BASE_URL,
    }
    text = out_setup.getvalue()
    assert "ESA EVE API access verified with your new credentials!" in text
    assert "eo.user@esa.int" in text
    assert "495,000 remaining" in text
    assert "eve_verified_key_987654" not in text

    # 5. Re-running ensure_eve_access with valid file prints existing credentials and never prompts
    def _fail_prompt(_: str) -> str:
        raise AssertionError("Should not prompt when EVE access already works!")

    out_existing = io.StringIO()
    res2 = ensure_eve_access(
        components=[eve_manifest],
        home_dir=home,
        env={},
        input_fn=_fail_prompt,
        probe_fn=_probe,
        out=out_existing,
    )
    assert res2 is not None
    assert res2.has_access is True
    assert "Existing EVE credentials:" in out_existing.getvalue()
    formatted = format_eve_credentials(res2.discovered, result=res2)
    assert "eo.user@esa.int" in formatted
    assert "(redacted)" in formatted

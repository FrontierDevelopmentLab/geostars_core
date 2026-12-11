"""Async HTTP/SSE client for the ESA Earth Virtual Expert (EVE) v1.9+ REST API."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

import httpx

from geostars_eve_mcp.config import (
    DEFAULT_EVE_BASE_URL,
    DEFAULT_STREAM_TIMEOUT,
    DEFAULT_TIMEOUT,
    EVEConfig,
    resolve_eve_config,
)


class EVEClientError(RuntimeError):
    """Base error for ESA EVE API communication failures."""


class EVEAuthError(EVEClientError):
    """Raised when EVE API credentials are missing, invalid, or rejected."""


class EVEAPIError(EVEClientError):
    """Raised when the EVE API returns a non-success HTTP status code."""

    def __init__(self, message: str, *, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code


class EVEStreamError(EVEClientError):
    """Raised when SSE streaming from EVE fails or returns invalid event JSON."""


class EVEClient:
    """Thin async HTTP + SSE client authenticating via ``Authorization: Bearer eve_...``."""

    def __init__(
        self,
        config: EVEConfig | None = None,
        *,
        base_url: str | None = None,
        api_key: str | None = None,
        timeout: float = DEFAULT_TIMEOUT,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.config = config or resolve_eve_config(base_url=base_url, api_key=api_key)
        self.base_url = (self.config.base_url or DEFAULT_EVE_BASE_URL).rstrip("/")
        self.api_key = self.config.api_key
        self._timeout = timeout
        self._transport = transport
        self._http: httpx.AsyncClient | None = None

    async def __aenter__(self) -> EVEClient:
        await self._ensure_client()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: Any,
    ) -> None:
        await self.close()

    async def _ensure_client(self) -> httpx.AsyncClient:
        if self._http is None:
            self._http = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self._timeout,
                transport=self._transport,
                headers={"Accept": "application/json"},
            )
        return self._http

    async def close(self) -> None:
        if self._http is not None:
            await self._http.aclose()
            self._http = None

    def _build_headers(
        self,
        *,
        auth_required: bool,
        accept: str = "application/json",
    ) -> dict[str, str]:
        headers: dict[str, str] = {"Accept": accept}
        if auth_required:
            if not self.api_key:
                raise EVEAuthError(
                    "EVE API key is required. Create an 'eve_...' key at "
                    "https://eve-chat.chat (Profile -> Settings -> API keys) and set "
                    "EVE_API_KEY or run ./scripts/install.sh to save "
                    "~/.config/eve/credentials.json."
                )
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _raise_for_status(self, response: httpx.Response) -> None:
        if response.status_code < 400:
            return
        detail: str
        try:
            body = response.json()
            if isinstance(body, dict):
                raw_detail = body.get("detail") or body.get("message") or body
                if isinstance(raw_detail, list):
                    detail = "; ".join(str(item) for item in raw_detail)
                else:
                    detail = str(raw_detail)
            else:
                detail = str(body)
        except Exception:
            detail = response.text.strip() or f"HTTP {response.status_code}"

        if response.status_code in {401, 403}:
            raise EVEAuthError(f"EVE authentication failed (HTTP {response.status_code}): {detail}")
        raise EVEAPIError(
            f"EVE API error (HTTP {response.status_code}): {detail}",
            status_code=response.status_code,
        )

    async def request_json(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        auth_required: bool = True,
        timeout: float | None = None,
    ) -> Any:
        client = await self._ensure_client()
        headers = self._build_headers(auth_required=auth_required)
        response = await client.request(
            method=method,
            url=path,
            params=params,
            json=json_body,
            headers=headers,
            timeout=timeout or self._timeout,
        )
        self._raise_for_status(response)
        if response.status_code == 204 or not response.content:
            return None
        return response.json()

    async def get(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        auth_required: bool = True,
        timeout: float | None = None,
    ) -> Any:
        return await self.request_json(
            "GET",
            path,
            params=params,
            auth_required=auth_required,
            timeout=timeout,
        )

    async def post(
        self,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        auth_required: bool = True,
        timeout: float | None = None,
    ) -> Any:
        return await self.request_json(
            "POST",
            path,
            params=params,
            json_body=json_body,
            auth_required=auth_required,
            timeout=timeout,
        )

    async def delete(
        self,
        path: str,
        *,
        auth_required: bool = True,
        timeout: float | None = None,
    ) -> Any:
        return await self.request_json(
            "DELETE",
            path,
            auth_required=auth_required,
            timeout=timeout,
        )

    async def stream_sse(
        self,
        path: str,
        *,
        json_body: dict[str, Any],
        timeout: float = DEFAULT_STREAM_TIMEOUT,
    ) -> AsyncIterator[dict[str, Any]]:
        """POST to an EVE SSE endpoint and yield parsed ``data: {...}`` event dicts."""
        client = await self._ensure_client()
        headers = self._build_headers(auth_required=True, accept="text/event-stream")
        async with client.stream(
            "POST",
            path,
            json=json_body,
            headers=headers,
            timeout=timeout,
        ) as response:
            if response.status_code >= 400:
                await response.aread()
                self._raise_for_status(response)

            async for line in response.aiter_lines():
                stripped = line.strip()
                if not stripped or not stripped.startswith("data:"):
                    continue
                data_str = stripped[5:].strip()
                if not data_str or data_str == "[DONE]":
                    return
                try:
                    event = json.loads(data_str)
                except json.JSONDecodeError as exc:
                    raise EVEStreamError(f"Invalid SSE event JSON from EVE: {exc}") from exc
                if not isinstance(event, dict):
                    continue
                yield event
                if str(event.get("type", "")) in {"final", "error", "stopped"}:
                    return

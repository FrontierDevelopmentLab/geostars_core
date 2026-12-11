# `geostars-eve` MCP Server (ESA Earth Virtual Expert)

Local containerized MCP server exposing the European Space Agency (ESA) **Earth Virtual Expert (EVE)** HTTP API (`v1.9.1`, default base URL `https://eve-chat.chat/api`).

## Credentials

EVE authenticates via self-service Bearer API keys (`eve_...`):

1. Sign up or sign in at [https://eve-chat.chat](https://eve-chat.chat).
2. Open **Profile menu -> Settings -> API keys -> Create key** and copy your `eve_...` token (shown once).
3. Provide credentials via either:
   - Environment variable `EVE_API_KEY` (and optional `EVE_BASE_URL`), or
   - Persistent global file `~/.config/eve/credentials.json` (`0600` permissions, mounted read-only into the container; configurable automatically via `./scripts/install.sh`):
     ```json
     {
       "api_key": "eve_...",
       "base_url": "https://eve-chat.chat/api"
     }
     ```

## Exposed Tools

- `check_eve_health(base_url=None)`: Unauthenticated health, version, and environment check (`GET /health`).
- `check_eve_account()`: Verifies `EVE_API_KEY` and returns the authenticated user profile and monthly token budget (`GET /users/me`, `GET /users/me/token-usage`).
- `list_eve_collections(base_url=None)`: Lists publicly available EO document collections (`GET /collections/public`, unauthenticated).
- `retrieve_eve_passages(query, collections=None, k=5, score_threshold=0.6, year=None)`: Direct EO RAG passage retrieval without LLM generation (`POST /retrieve`).
- `query_eve(question, collections=None, k=5, temperature=0.0, llm_type=None, score_threshold=0.6)`: Queries EVE's EO RAG assistant via `POST /conversations/{id}/stream-generate-agentic` with `public_mcp_servers=["eve_retrieval"]` and returns the assembled answer, sources/citations, execution `trace`, `trace_id`, `usage`, and `latencies` (using a temporary conversation that is cleaned up automatically).
- `list_eve_mcp_servers()`: Lists ESA and community MCP tool servers hosted inside EVE (`GET /mcp-servers`).
- `list_eve_models()`: Lists platform (`eve_jsc`, `fallback`, `jsc_large`), provider, and custom models available in EVE (`GET /models`).
- `query_eve_llm(question, llm_type="eve_jsc", custom_model_id=None, temperature=0.0, max_new_tokens=4096)`: Queries an EVE model directly with empty `public_collections=[]` and `public_mcp_servers=[]` for pure-LLM evaluation (temporary conversation cleaned up automatically).
- `query_eve_agentic(question, mcp_servers=None, collections=None, skills=None, temperature=0.1, max_new_tokens=8192, llm_type=None, agent=None)`: Runs EVE's agentic pipeline (`POST /conversations/{id}/stream-generate-agentic`) with selected hosted MCP servers and returns the assembled answer, tool calls, execution `trace`, `trace_id`, `citations`, `usage`, `latencies`, and sources.

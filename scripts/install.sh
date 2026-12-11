#!/usr/bin/env bash
# Interactive installer for geostars_core containerized skills and local MCP servers.
# Prompts for target coding agent and installation scope (global or project-local),
# checks Google Earth Engine and ESA EVE API access (with guided global credential
# setup if needed), and supports optional --agent / --scope / --project-dir /
# --skip-gee-check / --skip-eve-check shortcuts.
# Requires only Docker and Python 3.11+ on the host (no host pip/virtualenv install needed).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

if ! command -v python3 >/dev/null 2>&1; then
  echo "[error] python3 (>= 3.11) is required on PATH." >&2
  exit 1
fi

python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' || {
  echo "[error] Python 3.11 or newer is required (found: $(python3 --version 2>&1))." >&2
  exit 1
}

export PYTHONPATH="${REPO_ROOT}/src${PYTHONPATH:+:${PYTHONPATH}}"
exec python3 -m geostars_core.installer --repo-root "${REPO_ROOT}" "$@"

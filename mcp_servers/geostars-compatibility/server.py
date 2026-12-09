"""Container entrypoint for the geostars-compatibility local MCP server."""

from __future__ import annotations

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parent / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from geostars_compatibility_mcp.server import main, server  # noqa: E402

__all__ = ["main", "server"]

if __name__ == "__main__":
    main()

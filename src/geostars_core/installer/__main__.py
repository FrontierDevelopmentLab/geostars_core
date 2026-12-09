"""Entrypoint for ``python3 -m geostars_core.installer``."""

from __future__ import annotations

import sys

from geostars_core.installer.cli import main

if __name__ == "__main__":
    sys.exit(main())

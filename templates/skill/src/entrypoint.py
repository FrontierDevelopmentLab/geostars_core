"""Minimal container entrypoint template for a geostars_core skill."""

from __future__ import annotations

import argparse
import json
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Example containerized skill command.")
    parser.add_argument("--input", default="", help="Optional input value.")
    args = parser.parse_args(argv)
    print(json.dumps({"status": "ok", "input": args.input}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

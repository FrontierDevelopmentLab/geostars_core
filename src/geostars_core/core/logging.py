"""Stderr-only logging utilities safe for stdio MCP servers (stdlib-only)."""

from __future__ import annotations

import logging
import sys

DEFAULT_LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"


def configure_stderr_logging(
    level: int | str = logging.INFO,
    *,
    logger_name: str | None = None,
    fmt: str = DEFAULT_LOG_FORMAT,
    replace_handlers: bool = True,
) -> logging.Logger:
    """Configure a logger to emit strictly to ``sys.stderr``.

    Stdio-based MCP servers reserve ``sys.stdout`` exclusively for JSON-RPC
    frames. Calling this helper ensures neither application logs nor library
    logs corrupt stdout.
    """
    resolved_level = _parse_level(level)
    logger = logging.getLogger(logger_name)
    logger.setLevel(resolved_level)

    if replace_handlers:
        logger.handlers.clear()
    else:
        logger.handlers = [
            handler
            for handler in logger.handlers
            if not (isinstance(handler, logging.StreamHandler) and handler.stream is sys.stdout)
        ]

    handler = logging.StreamHandler(sys.stderr)
    handler.setLevel(resolved_level)
    handler.setFormatter(logging.Formatter(fmt))
    logger.addHandler(handler)

    if logger_name is not None:
        logger.propagate = False

    return logger


def _parse_level(level: int | str) -> int:
    if isinstance(level, int):
        return level
    numeric = logging.getLevelName(level.upper())
    if isinstance(numeric, int):
        return numeric
    raise ValueError(f"Unknown log level: {level!r}")

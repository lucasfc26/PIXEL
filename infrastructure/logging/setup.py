"""Logging configuration for PIXEL."""

from __future__ import annotations

import logging
from pathlib import Path


def configure_logging(level: str = "INFO", log_dir: str | Path = "data/logs") -> None:
    directory = Path(log_dir)
    directory.mkdir(parents=True, exist_ok=True)

    root = logging.getLogger()
    if root.handlers:
        root.setLevel(level.upper())
        return

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    stream = logging.StreamHandler()
    stream.setFormatter(formatter)

    file_handler = logging.FileHandler(directory / "pixel.log", encoding="utf-8")
    file_handler.setFormatter(formatter)

    root.setLevel(level.upper())
    root.addHandler(stream)
    root.addHandler(file_handler)

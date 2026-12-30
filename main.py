"""PIXEL application entry point.

FASE 0 exposes environment diagnostics and configuration loading.
Later phases will start the desktop overlay and assistant runtime.
"""

from __future__ import annotations

import argparse
import sys

from infrastructure.configuration.loader import load_settings
from infrastructure.logging.setup import configure_logging
from infrastructure.monitoring.environment import collect_environment_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pixel",
        description="PIXEL — assistente pessoal local.",
    )
    parser.add_argument(
        "--diagnose",
        action="store_true",
        help="Analisa o ambiente local e imprime o relatório da FASE 0.",
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Caminho opcional para settings.yaml.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = load_settings(args.config)
    configure_logging(settings.logging.level)

    if args.diagnose or len(sys.argv if argv is None else argv) == 0:
        report = collect_environment_report()
        print(report.render())
        return 0 if report.ready_for_phase_1 else 2

    print(
        "PIXEL FASE 0: fundação pronta. "
        "Use --diagnose para revisar o ambiente. "
        "A conversa local entra na FASE 1."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

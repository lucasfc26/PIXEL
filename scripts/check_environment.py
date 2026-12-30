"""Run the FASE 0 environment diagnostic."""

from infrastructure.monitoring.environment import collect_environment_report


def main() -> int:
    report = collect_environment_report()
    print(report.render())
    return 0 if report.ready_for_phase_1 else 2


if __name__ == "__main__":
    raise SystemExit(main())

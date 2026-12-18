"""Reports each check as it runs and remembers the failures."""

import sys

failures: list[str] = []


def check(label: str, passed: bool) -> None:
    print(f"{'PASS' if passed else 'FAIL'}  {label}", flush=True)
    if not passed:
        failures.append(label)


def finish() -> None:
    sys.exit(f"{len(failures)} failed: {'; '.join(failures)}" if failures else 0)

"""Runs the check suites side by side, each on its own copy of the build, and sums up the results.

    python tools/run_checks.py                    every suite in tests/
    python tools/run_checks.py spawns shinies     only these suites
    python tools/run_checks.py -j 4               at most 4 suites at a time
    python tools/run_checks.py --wrapper SCRIPT   each suite under a script that runs it, such as a watcher

The ROMs and the patch's symbols are copied first, so a build during the run does not change what
the suites test. Each suite's output goes to build/checks/<suite>.log.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TESTS = PROJECT / "tests"
CHECKS = PROJECT / "build" / "checks"
DURATIONS = CHECKS / "durations.json"
PATCHED_ROM = PROJECT / "build" / "blue_shiny.nds"
BASE_ROM = PROJECT / "roms" / "baserom.nds"
PATCH_ELF = PROJECT / "build" / "patch.elf"
# Suites that load a savestate another suite writes, and so run after it.
NEEDS = {"check_soft_reset": ("check_settings_town",)}
TIMEOUT_SECONDS = 900
POLL_SECONDS = 0.2
RESULT = re.compile(r"(PASS|FAIL)  (.*)$")  # As tests/checks.py prints them


@dataclass
class Run:
    suite: str
    process: subprocess.Popen
    log: Path
    started: float
    timed_out: bool = False


def suite_name(argument: str) -> str:
    name = Path(argument).stem
    return name if name.startswith("check_") else f"check_{name}"


def choose_suites(arguments: list[str]) -> list[str]:
    available = sorted(path.stem for path in TESTS.glob("check_*.py"))
    chosen = [suite_name(argument) for argument in arguments] or available
    unknown = [suite for suite in chosen if suite not in available]
    if unknown:
        sys.exit(f"No such suite: {', '.join(unknown)}")
    for suite in list(chosen):
        for needed in NEEDS.get(suite, ()):
            if needed not in chosen:
                print(f"{suite} loads a savestate from {needed}, so {needed} runs too.")
                chosen.append(needed)
    return chosen


def clone(source: Path, target: Path) -> None:
    """Copies a file. On APFS the copy shares the original's storage until one of them changes."""
    target.unlink(missing_ok=True)
    if subprocess.run(["cp", "-c", str(source), str(target)], capture_output=True).returncode != 0:
        shutil.copyfile(source, target)


def prepare_copies(suites: list[str]) -> dict[str, dict[str, str]]:
    """Gives each suite its own ROM file names, since the emulator keeps one cartridge save per name."""
    roms = CHECKS / "roms"
    roms.mkdir(parents=True, exist_ok=True)
    patch_elf = CHECKS / "patch.elf"
    clone(PATCH_ELF, patch_elf)
    environments = {}
    for suite in suites:
        patched_rom, base_rom = roms / f"blue_shiny_{suite}.nds", roms / f"baserom_{suite}.nds"
        clone(PATCHED_ROM, patched_rom)
        clone(BASE_ROM, base_rom)
        environments[suite] = {
            "BLUE_CHECK_PATCHED_ROM": str(patched_rom),
            "BLUE_CHECK_BASE_ROM": str(base_rom),
            "BLUE_CHECK_PATCH_ELF": str(patch_elf),
            "PYTHONUNBUFFERED": "1",
        }
    return environments


def start(suite: str, environment: dict[str, str], wrapper: list[str]) -> Run:
    log = CHECKS / f"{suite}.log"
    with open(log, "w") as output:
        process = subprocess.Popen(
            [sys.executable, *wrapper, str(TESTS / f"{suite}.py")],
            cwd=PROJECT,
            env={**os.environ, **environment},
            stdout=output,
            stderr=subprocess.STDOUT,
        )
    return Run(suite, process, log, time.monotonic())


def report(run: Run, seconds: float) -> tuple[bool, int]:
    """Prints one line for a finished suite, and its failures. Gives whether it passed, and its passing checks."""
    lines = run.log.read_text(errors="replace").splitlines()
    # The emulator's own output is buffered, so a result can follow part of one of its lines.
    results = [match.groups() for line in lines if (match := RESULT.search(line))]
    passed = sum(outcome == "PASS" for outcome, _ in results)
    failures = [f"FAIL  {label}" for outcome, label in results if outcome == "FAIL"]
    if run.timed_out:
        outcome = f"stopped after {TIMEOUT_SECONDS} s"
    elif run.process.returncode != 0 and not failures:
        outcome = f"crashed (exit code {run.process.returncode})"
    else:
        outcome = ""
    print(f"{run.suite:<26} {passed:>3} pass {len(failures):>3} fail {seconds:>5.0f} s  {outcome}".rstrip(), flush=True)
    for failure in failures:
        print(f"    {failure}", flush=True)
    if outcome.startswith("crashed"):
        traceback = next((index for index, line in enumerate(lines) if line.startswith("Traceback")), len(lines) - 8)
        for line in lines[max(traceback, 0):]:
            print(f"    {line}", flush=True)
    return not failures and not outcome, passed


def run_suites(suites: list[str], workers: int, wrapper: list[str]) -> tuple[bool, dict[str, float], int]:
    environments = prepare_copies(suites)
    durations = json.loads(DURATIONS.read_text()) if DURATIONS.exists() else {}
    # The longest suites start first. A suite with no known time counts as the longest.
    pending = sorted(suites, key=lambda suite: -durations.get(suite, float("inf")))
    running: dict[str, Run] = {}
    finished: dict[str, float] = {}
    all_passed, total_passed = True, 0
    try:
        while pending or running:
            for suite in list(pending):
                if len(running) >= workers:
                    break
                if any(needed in pending or needed in running for needed in NEEDS.get(suite, ())):
                    continue
                running[suite] = start(suite, environments[suite], wrapper)
                pending.remove(suite)
            time.sleep(POLL_SECONDS)
            for suite, run in list(running.items()):
                seconds = time.monotonic() - run.started
                if run.process.poll() is None:
                    if seconds > TIMEOUT_SECONDS:
                        run.timed_out = True
                        run.process.kill()
                        run.process.wait()
                    else:
                        continue
                del running[suite]
                suite_passed, passed_checks = report(run, seconds)
                all_passed = suite_passed and all_passed
                total_passed += passed_checks
                if not run.timed_out:
                    finished[suite] = seconds
    finally:
        for run in running.values():
            run.process.kill()
    DURATIONS.write_text(json.dumps({**durations, **finished}, indent=2, sort_keys=True))
    return all_passed, finished, total_passed


def minutes(seconds: float) -> str:
    return f"{int(seconds // 60)} min {int(seconds % 60):02d} s"


def count(number: int, noun: str) -> str:
    return f"{number} {noun}{'' if number == 1 else 's'}"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("suites", nargs="*", help="suite names, with or without check_ (default: all)")
    parser.add_argument(
        "-j",
        "--jobs",
        type=int,
        default=max(1, (os.cpu_count() or 1) - 2),
        help="suites at a time (default: two fewer than the cores, so the computer stays responsive)",
    )
    parser.add_argument("--wrapper", type=Path, help="a script that runs the suite named after it")
    arguments = parser.parse_args()

    suites = choose_suites(arguments.suites)
    CHECKS.mkdir(parents=True, exist_ok=True)
    for old_log in CHECKS.glob("*.log"):
        old_log.unlink()
    wrapper = [str(arguments.wrapper)] if arguments.wrapper else []
    print(f"Running {count(len(suites), 'suite')}, {arguments.jobs} at a time. Logs: {CHECKS.relative_to(PROJECT)}/", flush=True)

    started = time.monotonic()
    all_passed, finished, total_passed = run_suites(suites, arguments.jobs, wrapper)
    elapsed = time.monotonic() - started
    print(
        f"\n{'All passed' if all_passed else 'Some failed'}: {count(total_passed, 'check')} passed in {count(len(suites), 'suite')}, "
        f"in {minutes(elapsed)} ({minutes(sum(finished.values()))} of suite time).",
    )
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()

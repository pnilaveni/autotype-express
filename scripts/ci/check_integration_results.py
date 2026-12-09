"""Fail an integration job whose JUnit report shows that required tests did not really run.

    python scripts/ci/check_integration_results.py integration-macos-x86_64.xml

pytest reports a skipped test as a success, so without this check a CI job stays green when the
test window could not take keyboard focus or the Accessibility permission was missing. This
check allows only skips that reflect a genuine platform difference (listed below). Any other
skip, a failure, an error, a missing required test, or keystrokes recorded in another window
fails the job. It also prints the per-switch leak counts and switch timings for the log.
"""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET  # nosec B405 - parses this job's own pytest report
from pathlib import Path

# (test name, skip message) pairs that are expected on some platforms.
ALLOWED_SKIPS: tuple[tuple[str, str], ...] = (
    # The SendInput structure-size check only exists on Windows.
    (r"test_backend_is_sendinput_on_windows", r"Windows ABI check"),
    # Mac keyboards have no Pause key.
    (
        r"test_global_hotkey_reaches_the_qt_app\[Pause\]",
        r"Pause is not available here: The Pause key does not exist on Mac keyboards",
    ),
    # A desktop that already uses a combination (XFCE: Ctrl+Alt+Esc runs xkill). The app then
    # falls back to the next free combination, which the other parameters cover.
    (
        r"test_global_hotkey_reaches_the_qt_app\[[^\]]+\]",
        r"\S+ is not available here: already in use by another application",
    ),
)

# Tests that must run and pass on every desktop.
REQUIRED = (
    "test_complete_dummy_text_typed_exactly",
    "test_pause_and_resume_with_global_hotkey",
    "test_emergency_stop_with_global_hotkey",
    "test_focus_change_pauses_and_nothing_reaches_the_other_window",
    "test_switching_to_another_app_sends_it_no_keystrokes",
)

# Recorded properties that count characters typed into a window other than the destination.
LEAK_PROPERTIES = ("chars_in_other_window", "chars_in_other_app")


def _allowed(name: str, message: str) -> bool:
    return any(
        re.fullmatch(test, name) and re.fullmatch(reason, message.strip())
        for test, reason in ALLOWED_SKIPS
    )


def check(report: Path) -> list[str]:
    """Problems found in one JUnit report; empty when the run is complete."""
    root = ET.parse(report).getroot()  # noqa: S314  # nosec B314 - our own report
    problems: list[str] = []
    passed: set[str] = set()
    cases = list(root.iter("testcase"))
    if not cases:
        return [f"{report.name}: no tests ran"]
    for case in cases:
        name = case.get("name", "?")
        properties = {p.get("name"): p.get("value") for p in case.iter("property")}
        for key in LEAK_PROPERTIES:
            if key in properties:
                print(f"{name}: {key} = {properties[key]}")
        for key in ("chars_in_other_app_per_switch", "app_switch_seconds"):
            if key in properties:
                print(f"{name}: {key} = {properties[key]}")
        if case.find("failure") is not None or case.find("error") is not None:
            problems.append(f"{name}: failed")
            continue
        skipped = case.find("skipped")
        if skipped is not None:
            message = skipped.get("message") or ""
            if not _allowed(name, message):
                problems.append(f"{name}: skipped without a platform reason: {message}")
            continue
        passed.add(name.split("[", 1)[0])
        # The tests already assert their own limits; this catches a test that stops asserting.
        if properties.get("chars_in_other_app") not in (None, "0"):
            problems.append(f"{name}: keystrokes reached the other app")
    problems += [f"{name}: did not run and pass" for name in REQUIRED if name not in passed]
    return problems


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    problems = [problem for path in argv for problem in check(Path(path))]
    for problem in problems:
        print(f"::error::{problem}")
    if not problems:
        print("All required integration tests ran and passed; no keystrokes reached another app.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

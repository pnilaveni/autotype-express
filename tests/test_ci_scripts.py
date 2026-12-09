"""Tests for scripts/ci/check_integration_results.py (no silent skips in integration jobs)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]


def _load() -> ModuleType:
    path = ROOT / "scripts" / "ci" / "check_integration_results.py"
    spec = importlib.util.spec_from_file_location("check_integration_results", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_integration_results"] = module
    spec.loader.exec_module(module)
    return module


checker = _load()

PASSING = dict.fromkeys(checker.REQUIRED, "")


def _report(tmp_path: Path, cases: dict[str, str]) -> Path:
    """A JUnit report; each case's value is '', 'skip:<message>', 'fail' or 'leak:<count>'."""
    body = []
    for name, result in cases.items():
        inner = ""
        if result.startswith("skip:"):
            inner = f'<skipped message="{result[5:]}"/>'
        elif result == "fail":
            inner = '<failure message="assert False"/>'
        elif result.startswith("leak:"):
            prop = f'<property name="chars_in_other_app" value="{result[5:]}"/>'
            inner = f"<properties>{prop}</properties>"
        body.append(f'<testcase classname="t" name="{name}">{inner}</testcase>')
    path = tmp_path / "integration.xml"
    path.write_text(
        f'<testsuites><testsuite name="pytest">{"".join(body)}</testsuite></testsuites>',
        encoding="utf-8",
    )
    return path


def test_a_complete_run_passes(tmp_path: Path) -> None:
    cases = {
        **PASSING,
        "test_switching_to_another_app_sends_it_no_keystrokes": "leak:0",
        "test_backend_is_sendinput_on_windows": "skip:Windows ABI check",
        "test_global_hotkey_reaches_the_qt_app[Pause]": (
            "skip:Pause is not available here: The Pause key does not exist on Mac keyboards"
        ),
        "test_global_hotkey_reaches_the_qt_app[Ctrl+Alt+Esc]": (
            "skip:Ctrl+Alt+Esc is not available here: already in use by another application"
        ),
    }
    assert checker.check(_report(tmp_path, cases)) == []


def test_a_focus_skip_fails_the_job(tmp_path: Path) -> None:
    reason = "skip:test window could not take keyboard focus on this desktop"
    cases = {**PASSING, "test_focus_change_pauses_and_nothing_reaches_the_other_window": reason}
    problems = checker.check(_report(tmp_path, cases))
    assert any("skipped without a platform reason" in p for p in problems)
    assert any("did not run and pass" in p for p in problems)


def test_a_missing_accessibility_permission_fails_the_job(tmp_path: Path) -> None:
    skip = "skip:macOS Accessibility permission not granted to this process"
    problems = checker.check(_report(tmp_path, dict.fromkeys(PASSING, skip)))
    assert len(problems) == 2 * len(PASSING)


def test_an_allowed_reason_on_another_test_is_not_allowed(tmp_path: Path) -> None:
    cases = {
        **PASSING,
        "test_switching_to_another_app_sends_it_no_keystrokes": "skip:Windows ABI check",
    }
    assert checker.check(_report(tmp_path, cases))


def test_failures_missing_tests_and_leaks_fail_the_job(tmp_path: Path) -> None:
    cases = dict(PASSING)
    del cases["test_emergency_stop_with_global_hotkey"]
    cases["test_complete_dummy_text_typed_exactly"] = "fail"
    cases["test_switching_to_another_app_sends_it_no_keystrokes"] = "leak:2"
    problems = checker.check(_report(tmp_path, cases))
    assert any("test_emergency_stop_with_global_hotkey: did not run" in p for p in problems)
    assert any("test_complete_dummy_text_typed_exactly: failed" in p for p in problems)
    assert any("keystrokes reached the other app" in p for p in problems)


def test_an_empty_report_fails(tmp_path: Path) -> None:
    assert checker.check(_report(tmp_path, {})) != []


def test_main_returns_nonzero_on_problems(tmp_path: Path) -> None:
    good = _report(tmp_path, PASSING)
    assert checker.main([str(good)]) == 0
    bad = _report(tmp_path, {**PASSING, "test_pause_and_resume_with_global_hotkey": "skip:x"})
    assert checker.main([str(bad)]) == 1

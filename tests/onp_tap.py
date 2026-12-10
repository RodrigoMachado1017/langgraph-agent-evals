"""pytest plugin that prints a TAP report for `onp-spec verify`.

onp-spec looks for `@spec:AC-xxx` in each TAP test title. A Python test name
cannot contain `@` or `:`, so the tag lives in the test docstring and this
plugin appends the docstring to the node id.

Usage: python -m pytest -p tests.onp_tap tests
"""

from __future__ import annotations

_titles: dict[str, str] = {}
_results: list[tuple[str, str]] = []


def pytest_collection_modifyitems(items):
    for item in items:
        doc = " ".join((getattr(item.obj, "__doc__", None) or "").split())
        _titles[item.nodeid] = f"{item.nodeid} {doc}".strip()


def pytest_runtest_logreport(report):
    title = _titles.get(report.nodeid, report.nodeid)
    if report.when == "call":
        outcome = "skip" if report.skipped else ("pass" if report.passed else "fail")
    elif report.skipped and report.when == "setup":
        outcome = "skip"
    elif report.failed:
        outcome = "fail"
    else:
        return
    _results.append((title, outcome))


def pytest_terminal_summary(terminalreporter):
    write = terminalreporter.write_line
    write("")
    write("TAP version 13")
    for number, (title, outcome) in enumerate(_results, start=1):
        if outcome == "pass":
            write(f"ok {number} - {title}")
        elif outcome == "skip":
            write(f"ok {number} - {title} # SKIP")
        else:
            write(f"not ok {number} - {title}")
    write(f"1..{len(_results)}")

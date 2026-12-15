from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from check_all import _print_summary, main
from conftest import _stub_collect

TRACEBACK = "\n".join(
    [
        "Traceback (most recent call last):",
        '  File "check_noqa.py", line 40, in _check_python',
        "    tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))",
        "IndentationError: unindent does not match any outer indentation level",
    ]
)


def test_print_summary_shows_crash_not_issue_count(capsys: pytest.CaptureFixture[str]) -> None:
    _print_summary({"check-noqa": (False, "crashed"), "mypy": (True, 0)})
    output = capsys.readouterr().out
    assert "check-noqa" in output
    assert "FAIL   crashed" in output
    assert "issues" not in output


def test_print_summary_result_does_not_count_crash(capsys: pytest.CaptureFixture[str]) -> None:
    _print_summary({"check-noqa": (False, "crashed"), "check-abbrev": (False, 2)})
    result_line = next(line for line in capsys.readouterr().out.splitlines() if "Result" in line)
    assert "FAIL   2 issues" in result_line


def _run_main_with_noqa_output(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stderr: str) -> None:
    monkeypatch.setattr(sys, "argv", ["check-all", str(tmp_path)])
    ok = MagicMock(returncode=0, stdout="", stderr="")
    noqa = MagicMock(returncode=1, stdout="", stderr=stderr)

    def fake_run(command: list[str], **_: object) -> MagicMock:
        return noqa if command[0] == "check-noqa" else ok

    with (
        patch("check_all._collect", side_effect=_stub_collect(tmp_path, shell_names=["scripts/tool.sh"])),
        patch("subprocess.run", side_effect=fake_run),
        pytest.raises(SystemExit) as raised,
    ):
        main()
    assert raised.value.code == 1


def test_main_reports_crashed_checker_as_crash(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _run_main_with_noqa_output(tmp_path, monkeypatch, TRACEBACK)
    output = capsys.readouterr().out
    noqa_line = next(line for line in output.splitlines() if line.strip().startswith("check-noqa"))
    assert "FAIL   crashed" in noqa_line
    assert "4 issues" not in output
    assert "IndentationError" in output


def test_main_counts_findings_of_checker_that_did_not_crash(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _run_main_with_noqa_output(tmp_path, monkeypatch, "NOQA:a.py:1:# noqa\nNOQA:a.py:2:# noqa")
    noqa_line = next(line for line in capsys.readouterr().out.splitlines() if line.strip().startswith("check-noqa"))
    assert "FAIL   2 issues" in noqa_line

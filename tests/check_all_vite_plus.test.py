from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from check_all import main
from conftest import _make_files, _stub_collect, _write_config


def _install(tmp_path: Path, tools: Sequence[str]) -> None:
    _make_files(tmp_path, ["tsconfig.json", *[f"node_modules/.bin/{tool}" for tool in tools]])


def _binary(tmp_path: Path, tool: str) -> str:
    return str(tmp_path / "node_modules" / ".bin" / tool)


def _run_main(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    exit_codes: dict[tuple[str, ...], int] | None = None,
) -> tuple[int, list[list[str]], list[list[str]]]:
    codes = exit_codes or {}

    def run(command: list[str], **_: object) -> MagicMock:
        code = codes.get(tuple(command[:2]), 0)
        return MagicMock(returncode=code, stdout="Format issues found" if code else "", stderr="")

    monkeypatch.setattr(sys, "argv", ["check-all", str(tmp_path)])
    stub = _stub_collect(tmp_path, typescript_names=["src/main.ts"])
    with (
        patch("check_all._collect", side_effect=stub),
        patch("subprocess.run", side_effect=run) as mock_run,
        pytest.raises(SystemExit) as raised,
    ):
        main()
    commands = [list(call[0][0]) for call in mock_run.call_args_list]
    rows = [line.split() for line in capsys.readouterr().out.splitlines()]
    return int(raised.value.code or 0), commands, rows


def test_vite_plus_runs_vp_lint_with_oxlint_arguments(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _install(tmp_path, ["vp"])
    code, commands, rows = _run_main(tmp_path, monkeypatch, capsys)
    vite_plus = _binary(tmp_path, "vp")
    assert code == 0
    assert [vite_plus, "lint", "--type-aware", "--type-check", str(tmp_path / "src/main.ts")] in commands
    assert [vite_plus, "fmt", "--check"] in commands
    assert ["oxlint", "PASS"] in rows
    assert ["oxfmt", "PASS"] in rows


@pytest.mark.parametrize(("subcommand", "tool"), [("lint", "oxlint"), ("fmt", "oxfmt")])
def test_vite_plus_exit_code_decides_fail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], subcommand: str, tool: str
) -> None:
    _install(tmp_path, ["vp"])
    code, _, rows = _run_main(tmp_path, monkeypatch, capsys, {(_binary(tmp_path, "vp"), subcommand): 1})
    assert code == 1
    assert [tool, "FAIL"] in rows
    assert ["Format", "issues", "found"] in rows


def test_vite_plus_runs_from_project_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _install(tmp_path, ["vp"])
    monkeypatch.setattr(sys, "argv", ["check-all", str(tmp_path)])
    stub = _stub_collect(tmp_path, typescript_names=["src/main.ts"])
    with (
        patch("check_all._collect", side_effect=stub),
        patch("subprocess.run", return_value=MagicMock(returncode=0, stdout="", stderr="")) as mock_run,
        pytest.raises(SystemExit),
    ):
        main()
    vp_calls = [call for call in mock_run.call_args_list if call[0][0][0] == _binary(tmp_path, "vp")]
    assert len(vp_calls) == len(["lint", "fmt"])
    assert all(call[1]["cwd"] == tmp_path for call in vp_calls)


@pytest.mark.parametrize("tool", ["oxlint", "oxfmt"])
def test_direct_binary_wins_over_vite_plus(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tool: str
) -> None:
    _install(tmp_path, ["vp", tool])
    _, commands, _ = _run_main(tmp_path, monkeypatch, capsys)
    subcommand = {"oxlint": "lint", "oxfmt": "fmt"}[tool]
    assert any(command[0] == _binary(tmp_path, tool) for command in commands)
    assert [_binary(tmp_path, "vp"), subcommand] not in [command[:2] for command in commands]


def test_vite_plus_does_not_replace_knip_or_jscpd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _install(tmp_path, ["vp"])
    _, _, rows = _run_main(tmp_path, monkeypatch, capsys)
    assert ["knip", "SKIP", "not", "installed"] in rows
    assert ["jscpd", "SKIP", "not", "installed"] in rows


def test_vite_plus_satisfies_require_node_tools(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _install(tmp_path, ["vp", "knip", "jscpd"])
    _write_config(tmp_path, {"require_node_tools": True})
    code, _, rows = _run_main(tmp_path, monkeypatch, capsys)
    assert code == 0
    assert ["Result", "PASS"] in rows


@pytest.mark.parametrize("tool", ["oxlint", "oxfmt"])
def test_vite_plus_respects_skip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tool: str
) -> None:
    _install(tmp_path, ["vp"])
    _write_config(tmp_path, {"skip": [tool]})
    _, commands, rows = _run_main(tmp_path, monkeypatch, capsys)
    subcommand = {"oxlint": "lint", "oxfmt": "fmt"}[tool]
    assert [_binary(tmp_path, "vp"), subcommand] not in [command[:2] for command in commands]
    assert not any(row[:1] == [tool] for row in rows)


def test_without_vite_plus_both_skip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _install(tmp_path, [])
    _, commands, rows = _run_main(tmp_path, monkeypatch, capsys)
    assert not any("node_modules" in command[0] for command in commands)
    assert ["oxlint", "SKIP", "not", "installed"] in rows
    assert ["oxfmt", "SKIP", "not", "installed"] in rows

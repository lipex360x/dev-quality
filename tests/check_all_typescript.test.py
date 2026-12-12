from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from check_all import _collect, _is_test_file, _print_summary, main
from conftest import _make_files, _stub_collect, _write_config
from ts_source import TS_SUFFIXES

_NODE_TOOLS = ("oxlint", "oxfmt", "knip", "jscpd")


def _install(tmp_path: Path, tools: Sequence[str] = _NODE_TOOLS, tsconfig: bool = True) -> None:
    _make_files(tmp_path, [f"node_modules/.bin/{tool}" for tool in tools])
    if tsconfig:
        _make_files(tmp_path, ["tsconfig.json"])


def _run_main(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    run_result: MagicMock | list[MagicMock],
    flags: Sequence[str] = (),
    python_names: Sequence[str] = (),
    typescript_names: Sequence[str] = ("src/page.ts",),
) -> tuple[int, MagicMock]:
    monkeypatch.setattr(sys, "argv", ["check-all", *flags, str(tmp_path)])
    side_effect = run_result if isinstance(run_result, list) else None
    stub = _stub_collect(tmp_path, python_names=python_names, typescript_names=typescript_names)
    with (
        patch("check_all._collect", side_effect=stub),
        patch("subprocess.run", return_value=run_result, side_effect=side_effect) as mock_run,
        pytest.raises(SystemExit) as raised,
    ):
        main()
    return int(raised.value.code or 0), mock_run


def _commands(mock_run: MagicMock) -> list[list[str]]:
    return [list(call[0][0]) for call in mock_run.call_args_list]


def _command_for(mock_run: MagicMock, tool: str) -> list[str]:
    return next(command for command in _commands(mock_run) if command[0].endswith(f"/{tool}"))


def _ok() -> MagicMock:
    return MagicMock(returncode=0, stdout="", stderr="")


def test_collect_fallback_skips_build_folders(tmp_path: Path) -> None:
    names = ["src/page.ts", "node_modules/lib/index.js", ".next/server.js", "dist/app.js", "build/app.mjs"]
    _make_files(tmp_path, [*names, "coverage/report.js"])
    result = _collect(tmp_path, TS_SUFFIXES)
    assert [path.relative_to(tmp_path).as_posix() for path in result] == ["src/page.ts"]


@pytest.mark.parametrize("name", ["page.test.ts", "page.spec.tsx", "__tests__/page.ts"])
def test_is_test_file_typescript_patterns(name: str) -> None:
    assert _is_test_file(Path(name))


def test_print_summary_shows_skip_reason(capsys: pytest.CaptureFixture[str]) -> None:
    _print_summary({"eslint": (True, "not installed"), "mypy": (False, 2)})
    output = capsys.readouterr().out
    assert "SKIP   not installed" in output
    assert "FAIL   2 issues" in output


def test_main_runs_every_node_tool(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _install(tmp_path)
    code, mock_run = _run_main(tmp_path, monkeypatch, _ok())
    assert code == 0
    for tool in _NODE_TOOLS:
        assert _command_for(mock_run, tool)[0] == str(tmp_path / "node_modules" / ".bin" / tool)


def test_main_node_tools_run_from_project_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _install(tmp_path)
    _, mock_run = _run_main(tmp_path, monkeypatch, _ok())
    node_calls = [call for call in mock_run.call_args_list if "node_modules" in call[0][0][0]]
    assert len(node_calls) == len(_NODE_TOOLS)
    assert all(call[1]["cwd"] == tmp_path for call in node_calls)


def test_main_node_tool_arguments(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _install(tmp_path)
    _, mock_run = _run_main(tmp_path, monkeypatch, _ok())
    page = str(tmp_path / "src/page.ts")
    assert _command_for(mock_run, "oxlint")[1:] == ["--type-aware", "--type-check", page]
    assert _command_for(mock_run, "oxfmt")[1:] == ["--check"]
    assert _command_for(mock_run, "knip")[1:] == ["--no-progress"]


def test_main_oxlint_without_tsconfig_skips_type_flags(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _install(tmp_path, tsconfig=False)
    _, mock_run = _run_main(tmp_path, monkeypatch, _ok())
    assert _command_for(mock_run, "oxlint")[1:] == [str(tmp_path / "src/page.ts")]


def _summary_rows(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    outcomes: dict[str, tuple[int, str]],
) -> tuple[int, list[list[str]]]:
    _install(tmp_path)

    def run(command: list[str], **_: object) -> MagicMock:
        code, output = outcomes.get(Path(command[0]).name, (0, ""))
        return MagicMock(returncode=code, stdout=output, stderr="")

    monkeypatch.setattr(sys, "argv", ["check-all", str(tmp_path)])
    stub = _stub_collect(tmp_path, python_names=["one.py"], typescript_names=["src/page.ts"])
    with (
        patch("check_all._collect", side_effect=stub),
        patch("subprocess.run", side_effect=run),
        pytest.raises(SystemExit) as raised,
    ):
        main()
    return int(raised.value.code or 0), [line.split() for line in capsys.readouterr().out.splitlines()]


@pytest.mark.parametrize("tool", _NODE_TOOLS)
def test_main_failing_node_tool_shows_fail_without_count(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tool: str
) -> None:
    report = "Unused files (1)\nsrc/page.ts\n\nDone"
    code, rows = _summary_rows(tmp_path, monkeypatch, capsys, {tool: (1, report)})
    assert code == 1
    assert [tool, "FAIL"] in rows
    assert ["Result", "FAIL"] in rows
    assert ["src/page.ts"] in rows


def test_main_total_equals_sum_of_failing_rows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    outcomes = {
        "check-abbrev": (1, "ABBREV:one.py:1:ext\nABBREV:one.py:2:ext"),
        "check-size": (1, "SIZE:one.py:900"),
        "bandit": (0, "Run started\n\nNo issues identified."),
        "pylint": (0, "Your code has been rated at 10.00/10"),
        "knip": (1, "Unused files (1)\nsrc/page.ts"),
    }
    code, rows = _summary_rows(tmp_path, monkeypatch, capsys, outcomes)
    assert code == 1
    assert ["check-abbrev", "FAIL", "2", "issues"] in rows
    assert ["check-size", "FAIL", "1", "issue"] in rows
    assert ["bandit", "PASS"] in rows
    assert ["knip", "FAIL"] in rows
    assert ["Result", "FAIL", "3", "issues"] in rows


def test_main_missing_binaries_show_skip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    code, mock_run = _run_main(tmp_path, monkeypatch, _ok())
    output = capsys.readouterr().out
    assert code == 0
    assert not any("node_modules" in command[0] for command in _commands(mock_run))
    for tool in _NODE_TOOLS:
        assert any(line.split() == [tool, "SKIP", "not", "installed"] for line in output.splitlines())


def _rows(capsys: pytest.CaptureFixture[str]) -> list[list[str]]:
    return [line.split() for line in capsys.readouterr().out.splitlines()]


def test_main_require_node_tools_fails_on_missing_binaries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _write_config(tmp_path, {"require_node_tools": True})
    code, mock_run = _run_main(tmp_path, monkeypatch, _ok())
    rows = _rows(capsys)
    assert code == 1
    assert not any("node_modules" in command[0] for command in _commands(mock_run))
    for tool in _NODE_TOOLS:
        assert [tool, "FAIL", "not", "installed"] in rows
    assert ["Result", "FAIL"] in rows


@pytest.mark.parametrize("missing", _NODE_TOOLS)
def test_main_require_node_tools_fails_on_one_missing_binary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], missing: str
) -> None:
    _install(tmp_path, tools=[tool for tool in _NODE_TOOLS if tool != missing])
    _write_config(tmp_path, {"require_node_tools": True})
    code, _ = _run_main(tmp_path, monkeypatch, _ok())
    rows = _rows(capsys)
    assert code == 1
    assert [row[0] for row in rows if row[1:] == ["FAIL", "not", "installed"]] == [missing]


def test_main_require_node_tools_passes_when_installed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _install(tmp_path)
    _write_config(tmp_path, {"require_node_tools": True})
    code, _ = _run_main(tmp_path, monkeypatch, _ok())
    assert code == 0


@pytest.mark.parametrize("skipped", _NODE_TOOLS)
def test_main_require_node_tools_ignores_skipped_tool(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], skipped: str
) -> None:
    _install(tmp_path, tools=[tool for tool in _NODE_TOOLS if tool != skipped])
    _write_config(tmp_path, {"require_node_tools": True, "skip": [skipped]})
    code, _ = _run_main(tmp_path, monkeypatch, _ok())
    assert code == 0
    assert not any(row[:1] == [skipped] for row in _rows(capsys))


def test_main_require_node_tools_false_keeps_skip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _write_config(tmp_path, {"require_node_tools": False})
    code, _ = _run_main(tmp_path, monkeypatch, _ok())
    assert code == 0
    assert ["oxlint", "SKIP", "not", "installed"] in _rows(capsys)


def test_main_require_node_tools_ignored_without_typescript_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _write_config(tmp_path, {"require_node_tools": True})
    code, _ = _run_main(tmp_path, monkeypatch, _ok(), python_names=["one.py", "two.py"], typescript_names=())
    assert code == 0
    assert not any(row[:1] == [tool] for row in _rows(capsys) for tool in _NODE_TOOLS)


def test_main_no_cache_runs_same_node_commands(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _install(tmp_path)
    _, cached_run = _run_main(tmp_path, monkeypatch, _ok())
    _, uncached_run = _run_main(tmp_path, monkeypatch, _ok(), flags=["--no-cache"])
    for tool in _NODE_TOOLS:
        assert _command_for(cached_run, tool) == _command_for(uncached_run, tool)


def test_main_jscpd_replaces_check_duplicate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _install(tmp_path)
    _write_config(tmp_path, {"min_duplicate_lines": 9})
    _, mock_run = _run_main(
        tmp_path,
        monkeypatch,
        _ok(),
        python_names=["one.py", "two.py", "tests/three.py"],
        typescript_names=["src/page.ts", "src/page.test.ts"],
    )
    assert not any("--enable=R0801" in command for command in _commands(mock_run))
    jscpd = _command_for(mock_run, "jscpd")
    assert jscpd[1:7] == ["--min-lines", "9", "--exit-code", "1", "--reporters", "console"]
    assert sorted(jscpd[7:]) == sorted(str(tmp_path / name) for name in ["one.py", "two.py", "src/page.ts"])


def test_main_python_project_still_runs_check_duplicate(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _install(tmp_path)
    _, mock_run = _run_main(tmp_path, monkeypatch, _ok(), python_names=["one.py", "two.py"], typescript_names=())
    commands = _commands(mock_run)
    assert any("--enable=R0801" in command for command in commands)
    assert not any("node_modules" in command[0] for command in commands)


@pytest.mark.parametrize("tool", _NODE_TOOLS)
def test_main_skip_config_prevents_node_tool(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tool: str
) -> None:
    _install(tmp_path)
    _write_config(tmp_path, {"skip": [tool]})
    _, mock_run = _run_main(tmp_path, monkeypatch, _ok())
    assert not any(command[0].endswith(f"/{tool}") for command in _commands(mock_run))
    assert not any(line.split()[:1] == [tool] for line in capsys.readouterr().out.splitlines())


def test_main_custom_checkers_receive_typescript_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _, mock_run = _run_main(tmp_path, monkeypatch, _ok(), python_names=["one.py"])
    abbrev = next(command for command in _commands(mock_run) if command[0] == "check-abbrev")
    assert str(tmp_path / "src/page.ts") in abbrev
    assert str(tmp_path / "one.py") in abbrev

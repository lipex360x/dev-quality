from __future__ import annotations

import os
import shlex
import stat
import subprocess
from pathlib import Path

import pytest
import yaml

_REPOSITORY = Path(__file__).parent.parent
_HOOKS_FILE = _REPOSITORY / ".pre-commit-hooks.yaml"
_SOURCE = "src/main.ts"


def _hook(hook_id: str) -> dict[str, object]:
    hooks = yaml.safe_load(_HOOKS_FILE.read_text(encoding="utf-8"))
    return next(hook for hook in hooks if hook["id"] == hook_id)


def _install_fake(project: Path, name: str, exit_code: int = 0) -> None:
    binary = project / "node_modules" / ".bin" / name
    binary.parent.mkdir(parents=True, exist_ok=True)
    binary.write_text(f'#!/usr/bin/env bash\necho "{name} $*"\nexit {exit_code}\n', encoding="utf-8")
    binary.chmod(binary.stat().st_mode | stat.S_IXUSR)


def _run_hook(project: Path, hook_id: str) -> subprocess.CompletedProcess[str]:
    hook = _hook(hook_id)
    assert hook["language"] == "script"
    program, *arguments = shlex.split(str(hook["entry"]))
    files = [] if hook.get("pass_filenames") is False else [_SOURCE]
    environment = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    return subprocess.run(
        [str(_REPOSITORY / program), *arguments, *files],
        cwd=project,
        capture_output=True,
        text=True,
        env=environment,
        check=False,
    )


def test_oxlint_hook_runs_vp_lint_when_only_vite_plus_is_installed(tmp_path: Path) -> None:
    _install_fake(tmp_path, "vp")
    result = _run_hook(tmp_path, "oxlint")
    assert result.returncode == 0
    assert result.stdout.strip() == f"vp lint --type-aware --type-check {_SOURCE}"


def test_oxfmt_hook_runs_vp_fmt_when_only_vite_plus_is_installed(tmp_path: Path) -> None:
    _install_fake(tmp_path, "vp")
    result = _run_hook(tmp_path, "oxfmt")
    assert result.returncode == 0
    assert result.stdout.strip() == "vp fmt --check"


@pytest.mark.parametrize("hook_id", ["oxlint", "oxfmt"])
def test_vite_plus_failure_fails_the_hook(tmp_path: Path, hook_id: str) -> None:
    _install_fake(tmp_path, "vp", exit_code=1)
    assert _run_hook(tmp_path, hook_id).returncode == 1


def test_oxlint_hook_prefers_the_direct_binary(tmp_path: Path) -> None:
    _install_fake(tmp_path, "oxlint")
    _install_fake(tmp_path, "vp")
    result = _run_hook(tmp_path, "oxlint")
    assert result.returncode == 0
    assert result.stdout.strip() == f"oxlint --type-aware --type-check {_SOURCE}"


def test_oxfmt_hook_prefers_the_direct_binary(tmp_path: Path) -> None:
    _install_fake(tmp_path, "oxfmt")
    _install_fake(tmp_path, "vp")
    result = _run_hook(tmp_path, "oxfmt")
    assert result.returncode == 0
    assert result.stdout.strip() == "oxfmt --check"


@pytest.mark.parametrize("hook_id", ["oxlint", "oxfmt"])
def test_hook_without_tools_names_both_paths(tmp_path: Path, hook_id: str) -> None:
    result = _run_hook(tmp_path, hook_id)
    assert result.returncode == 1
    assert f"node_modules/.bin/{hook_id}" in result.stderr
    assert "node_modules/.bin/vp" in result.stderr


@pytest.mark.parametrize("hook_id", ["oxlint", "oxfmt"])
def test_hook_script_is_executable(hook_id: str) -> None:
    program = shlex.split(str(_hook(hook_id)["entry"]))[0]
    assert os.access(_REPOSITORY / program, os.X_OK)

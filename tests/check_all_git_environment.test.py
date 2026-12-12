from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
from check_all import _collect
from conftest import _make_files

_PY_SUFFIXES = frozenset([".py"])
_SOURCE_FILES = ["scripts/tool.py", "web/app.py", "web/library/helper.py"]
_IGNORED_FILES = ["web/node_modules/package/build.py"]
_IDENTITY = ["-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false"]


def _git(cwd: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", *_IDENTITY, *arguments],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


@pytest.fixture
def main_checkout(tmp_path: Path) -> Path:
    repository = tmp_path / "repo"
    _make_files(repository, [*_SOURCE_FILES, *_IGNORED_FILES])
    (repository / ".gitignore").write_text("node_modules/\n", encoding="utf-8")
    _git(repository, "init")
    _git(repository, "add", ".")
    _git(repository, "commit", "-m", "initial")
    return repository


@pytest.fixture
def linked_worktree(main_checkout: Path) -> Path:
    worktree = main_checkout.parent / "repo-worktree"
    _git(main_checkout, "worktree", "add", str(worktree), "-b", "work")
    _make_files(worktree, _IGNORED_FILES)
    return worktree


@pytest.fixture(params=["main_checkout", "linked_worktree"])
def checkout(request: pytest.FixtureRequest) -> Path:
    path: Path = request.getfixturevalue(request.param)
    return path


def _collect_names(root: Path) -> list[str]:
    return [path.relative_to(root).as_posix() for path in _collect(root, _PY_SUFFIXES)]


def _hook_environment(checkout: Path) -> dict[str, str]:
    git_directory = _git(checkout, "rev-parse", "--absolute-git-dir")
    return {
        "GIT_DIR": git_directory,
        "GIT_WORK_TREE": str(checkout),
        "GIT_INDEX_FILE": f"{git_directory}/index",
    }


def test_tests_do_not_inherit_git_variables() -> None:
    inherited = {name for name in os.environ if name.startswith("GIT_")}
    assert inherited == {"GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM"}


def test_collect_skips_ignored_files_in_linked_worktree_hook(
    linked_worktree: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GIT_DIR", _hook_environment(linked_worktree)["GIT_DIR"])
    assert _collect_names(linked_worktree / "web") == ["app.py", "library/helper.py"]


@pytest.mark.parametrize(
    "variables",
    [
        ["GIT_DIR"],
        ["GIT_INDEX_FILE"],
        ["GIT_DIR", "GIT_INDEX_FILE"],
        ["GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"],
    ],
    ids="+".join,
)
@pytest.mark.parametrize(
    ("folder", "expected"),
    [(".", _SOURCE_FILES), ("web", ["app.py", "library/helper.py"])],
    ids=["root", "subfolder"],
)
def test_collect_gives_same_files_with_and_without_hook_variables(
    checkout: Path,
    folder: str,
    expected: list[str],
    variables: list[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert _collect_names(checkout / folder) == expected
    hook_environment = _hook_environment(checkout)
    for name in variables:
        monkeypatch.setenv(name, hook_environment[name])
    assert _collect_names(checkout / folder) == expected


def test_collect_ignores_variables_of_another_repository(
    main_checkout: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    other = tmp_path / "other"
    _make_files(other, ["unrelated.py"])
    _git(other, "init")
    _git(other, "add", ".")
    for name, value in _hook_environment(other).items():
        monkeypatch.setenv(name, value)
    assert _collect_names(main_checkout / "web") == ["app.py", "library/helper.py"]


def test_collect_keeps_git_configuration_variables(main_checkout: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    excludes = main_checkout.parent / "excludes"
    excludes.write_text("library/\n", encoding="utf-8")
    _make_files(main_checkout, ["web/library/untracked.py"])
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "core.excludesFile")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", str(excludes))
    assert _collect_names(main_checkout / "web") == ["app.py", "library/helper.py"]

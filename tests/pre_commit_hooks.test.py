from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

_HOOKS_FILE = Path(__file__).parent.parent / ".pre-commit-hooks.yaml"
_TS_TYPES = {"ts", "tsx", "javascript", "jsx"}
_OXC_SCRIPT = "stacks/typescript/hooks/run-oxc-tool.sh"


def _hooks() -> dict[str, dict[str, Any]]:
    return {hook["id"]: hook for hook in yaml.safe_load(_HOOKS_FILE.read_text(encoding="utf-8"))}


@pytest.mark.parametrize("hook_id", ["check-abbrev", "check-comments", "check-size", "check-repeated", "check-all"])
def test_shared_hooks_accept_python_shell_and_typescript(hook_id: str) -> None:
    types = set(_hooks()[hook_id]["types_or"])
    assert {"python", "shell"} | _TS_TYPES <= types


def test_check_noqa_accepts_python_and_typescript() -> None:
    types = set(_hooks()["check-noqa"]["types_or"])
    assert {"python"} | _TS_TYPES <= types


@pytest.mark.parametrize("tool", ["knip", "jscpd"])
def test_node_hook_runs_project_binary(tool: str) -> None:
    hook = _hooks()[tool]
    assert hook["language"] == "system"
    assert str(hook["entry"]).startswith(f"node_modules/.bin/{tool}")


@pytest.mark.parametrize("tool", ["oxfmt", "knip", "jscpd"])
def test_project_wide_node_hooks_do_not_receive_filenames(tool: str) -> None:
    assert _hooks()[tool]["pass_filenames"] is False


def test_oxlint_hook_checks_types() -> None:
    assert _hooks()["oxlint"]["entry"] == f"{_OXC_SCRIPT} oxlint lint --type-aware --type-check"


def test_oxfmt_hook_checks_format() -> None:
    assert _hooks()["oxfmt"]["entry"] == f"{_OXC_SCRIPT} oxfmt fmt --check"


@pytest.mark.parametrize("removed", ["tsc", "eslint", "prettier"])
def test_replaced_node_hooks_are_gone(removed: str) -> None:
    assert removed not in _hooks()


def test_jscpd_hook_covers_every_stack() -> None:
    types = set(_hooks()["jscpd"]["types_or"])
    assert {"python", "shell"} | _TS_TYPES <= types

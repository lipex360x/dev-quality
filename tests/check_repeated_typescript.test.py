from __future__ import annotations

from pathlib import Path

import pytest
from check_repeated import check_file


def _ts(tmp_path: Path, lines: list[str], name: str = "sample.ts") -> Path:
    path = tmp_path / name
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


@pytest.mark.parametrize(
    "line",
    [
        "const gitignore = project.root + '/.gitignore';",
        "let gitignore: string = project.root + '/.gitignore'",
        "export const gitignore = project.root + suffix;",
        "gitignore = project.root + '/.gitignore';",
    ],
)
def test_ts_repeated_value_assignment_flagged(tmp_path: Path, line: str) -> None:
    path = _ts(tmp_path, [line] * 3)
    findings = check_file(path)
    assert findings == [f"REPEATED:{path}:1,2,3:{line}"]


@pytest.mark.parametrize(
    "line",
    [
        "const configuration = loadConfiguration(path);",
        "const configuration = { name: 'value', size: 2 };",
        "const configuration = [firstItem, secondItem];",
        "const configuration = `${firstItem}-${second}`;",
        "const isConfigurationReady = true;",
        "const configurationValue = undefined;",
        "let configurationCount: number = 42;",
        "const handleConfiguration = () => run();",
        "// const gitignore = project.root + suffix;",
        " * const gitignore = project.root + suffix;",
        "@Decorator() const gitignore = project.root + x;",
        "gitignore = project.root + '/.gitignore',",
        'className="mt-2 w-full rounded-xl border border-white/10 bg-black/40"',
        "gitignore = project.root + '/.gitignore'",
    ],
)
def test_ts_noise_not_flagged(tmp_path: Path, line: str) -> None:
    assert check_file(_ts(tmp_path, [line] * 3)) == []


def test_ts_every_suffix_uses_typescript_rule(tmp_path: Path) -> None:
    line = "const gitignore = project.root + suffix;"
    for suffix in (".tsx", ".js", ".jsx", ".mjs", ".cjs"):
        path = _ts(tmp_path, [line] * 3, f"sample{suffix}")
        assert len(check_file(path)) == 1

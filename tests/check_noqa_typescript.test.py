from __future__ import annotations

import sys
from pathlib import Path

import pytest
from check_noqa import check_file, main


def _ts(tmp_path: Path, content: str, name: str = "sample.ts") -> Path:
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


@pytest.mark.parametrize(
    "suppression",
    [
        "// eslint-disable-next-line no-console",
        "console.log(1); // eslint-disable-line",
        "/* eslint-disable */",
        "// eslint-disable no-console",
        "// oxlint-disable-next-line no-console",
        "console.log(1); // oxlint-disable-line",
        "/* oxlint-disable */",
        "// @ts-ignore",
        "// @ts-nocheck",
        "// @ts-expect-error",
        "// @ts-expect-error:",
        "/* @ts-expect-error */",
    ],
)
def test_ts_suppression_flagged(tmp_path: Path, suppression: str) -> None:
    path = _ts(tmp_path, f"const total = 1;\n{suppression}\n")
    findings = check_file(path)
    assert len(findings) == 1
    assert findings[0].startswith(f"NOQA:{path}:2:")


@pytest.mark.parametrize(
    "allowed",
    [
        "// @ts-expect-error vendor types miss the overload",
        "// @ts-expect-error: vendor types miss the overload",
        "// @ts-expect-error - vendor types miss the overload",
        "/* eslint-enable */",
        "/* oxlint-enable */",
        "// @ts-check",
        "// regular comment about eslint-disable",
    ],
)
def test_ts_non_suppression_not_flagged(tmp_path: Path, allowed: str) -> None:
    assert check_file(_ts(tmp_path, f"{allowed}\nconst total = 1;\n")) == []


def test_ts_suppression_text_in_string_not_flagged(tmp_path: Path) -> None:
    assert check_file(_ts(tmp_path, 'const text = "// @ts-ignore";\n')) == []


def test_ts_unreadable_file_returns_empty(tmp_path: Path) -> None:
    path = tmp_path / "binary.ts"
    path.write_bytes(b"\xff\xfe\x00")
    assert check_file(path) == []


def test_main_exits_1_for_every_typescript_suffix(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for suffix in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"):
        path = _ts(tmp_path, "// @ts-ignore\n", f"sample{suffix}")
        monkeypatch.setattr(sys, "argv", ["check-noqa", str(path)])
        with pytest.raises(SystemExit) as raised:
            main()
        assert raised.value.code == 1


def test_tsx_directive_in_jsx_text_not_flagged(tmp_path: Path) -> None:
    path = tmp_path / "help.tsx"
    path.write_text("const help = <p>Use // eslint-disable here</p>;\n// @ts-ignore\n", encoding="utf-8")
    assert check_file(path) == [f"NOQA:{path}:2:// @ts-ignore"]

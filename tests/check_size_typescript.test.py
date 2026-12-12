from __future__ import annotations

import sys
from pathlib import Path

import pytest
from check_size import _check_typescript, _is_test_file, _scan_file, main


def _lines(count: int) -> str:
    return "".join(f"const value{index} = {index};\n" for index in range(count))


def _function(name: str, count: int) -> str:
    body = "".join(f"  run({index});\n" for index in range(count - 2))
    return f"export function {name}(items: Item[]): void {{\n{body}}}\n"


def _ts(tmp_path: Path, content: str, name: str = "sample.ts") -> Path:
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def test_ts_clean_file(tmp_path: Path) -> None:
    assert _check_typescript(_ts(tmp_path, _lines(5)), 10, 5) == []


def test_ts_file_too_long(tmp_path: Path) -> None:
    path = _ts(tmp_path, _lines(11))
    assert _check_typescript(path, 10, 5) == [f"FILE_TOO_LONG:{path}:11"]


def test_ts_function_at_limit(tmp_path: Path) -> None:
    assert _check_typescript(_ts(tmp_path, _function("buildReport", 5)), 100, 5) == []


def test_ts_function_too_long(tmp_path: Path) -> None:
    path = _ts(tmp_path, _lines(2) + _function("buildReport", 6))
    assert _check_typescript(path, 100, 5) == [f"FUNC_TOO_LONG:{path}:3:buildReport:6"]


def test_ts_arrow_and_method_too_long(tmp_path: Path) -> None:
    body = "".join(f"    run({index});\n" for index in range(4))
    content = f"const handle = () => {{\n{body}}};\nclass Store {{\n  load() {{\n{body}  }}\n}}\n"
    path = _ts(tmp_path, content)
    assert _check_typescript(path, 100, 5) == [
        f"FUNC_TOO_LONG:{path}:1:handle:6",
        f"FUNC_TOO_LONG:{path}:8:load:6",
    ]


def test_ts_expression_arrow_ignored(tmp_path: Path) -> None:
    assert _check_typescript(_ts(tmp_path, "const double = (value: number) => value * 2;\n"), 100, 1) == []


def test_ts_anonymous_callback_ignored(tmp_path: Path) -> None:
    body = "".join(f"  run({index});\n" for index in range(10))
    assert _check_typescript(_ts(tmp_path, f"describe('suite', () => {{\n{body}}});\n"), 100, 5) == []


def test_ts_unreadable_file_reports_read_error(tmp_path: Path) -> None:
    path = tmp_path / "missing.ts"
    assert _check_typescript(path, 100, 5)[0].startswith(f"READ_ERROR:{path}:")


@pytest.mark.parametrize("name", ["page.test.ts", "page.spec.tsx", "__tests__/page.ts", "util.test.mjs"])
def test_is_test_file_typescript_patterns(name: str) -> None:
    assert _is_test_file(Path(name))


def test_is_test_file_rejects_regular_typescript() -> None:
    assert not _is_test_file(Path("src/page.tsx"))


def test_scan_file_dispatches_every_typescript_suffix(tmp_path: Path) -> None:
    for suffix in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"):
        path = _ts(tmp_path, _lines(3), f"sample{suffix}")
        assert _scan_file(path, 2, 5) == [f"FILE_TOO_LONG:{path}:3"]


def test_main_uses_test_file_limit_for_spec(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = _ts(tmp_path, _lines(12), "page.spec.ts")
    monkeypatch.setenv("CHECK_SIZE_MAX_FILE", "10")
    monkeypatch.setenv("CHECK_SIZE_MAX_TEST_FILE", "20")
    monkeypatch.setattr(sys, "argv", ["check-size", str(path)])
    with pytest.raises(SystemExit) as raised:
        main()
    assert raised.value.code == 0


def test_tsx_function_size_is_the_same_with_url_in_text(tmp_path: Path) -> None:
    template = (
        "export function List({ items }: Properties) {\n"
        "  return <p>TEXT {items.map((item) => (\n"
        "    <b>{item}</b>\n"
        "  ))}</p>;\n"
        "}\n"
    )
    for text in ("example", "https://example.com"):
        path = _ts(tmp_path, template.replace("TEXT", text), "list.tsx")
        assert _check_typescript(path, 100, 4) == [f"FUNC_TOO_LONG:{path}:1:List:5"]

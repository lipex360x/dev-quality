from __future__ import annotations

import sys
import textwrap
from pathlib import Path

import pytest
from check_abbrev import _check_typescript_file, _scan_file, main

_DENY: frozenset[str] = frozenset(["cfg", "err", "evt", "idx", "req", "res", "props"])
_ALLOW: frozenset[str] = frozenset(["_", "id", "ok"])


def _ts(tmp_path: Path, content: str, name: str = "sample.ts") -> Path:
    path = tmp_path / name
    path.write_text(textwrap.dedent(content), encoding="utf-8")
    return path


def _flagged(path: Path) -> list[str]:
    return _check_typescript_file(path, _DENY, _ALLOW, 2)


def test_ts_clean_file_has_no_findings(tmp_path: Path) -> None:
    path = _ts(tmp_path, "const total = items.length;\nfunction buildReport(items: Item[]) {\n  return items;\n}\n")
    assert _flagged(path) == []


def test_ts_flags_const_with_path_and_line(tmp_path: Path) -> None:
    path = _ts(tmp_path, "const total = 1;\nconst cfg = load();\n")
    assert _flagged(path) == [f"ABBREV:{path}:2:cfg"]


def test_ts_flags_short_name_by_min_length(tmp_path: Path) -> None:
    path = _ts(tmp_path, "let xy = 1;\n")
    assert _flagged(path) == [f"ABBREV:{path}:1:xy"]


def test_ts_allowlist_wins(tmp_path: Path) -> None:
    path = _ts(tmp_path, "const id = 1;\nconst ok = true;\n")
    assert _flagged(path) == []


def test_ts_flags_destructured_names(tmp_path: Path) -> None:
    path = _ts(tmp_path, "const { body: req, status } = response;\n")
    assert _flagged(path) == [f"ABBREV:{path}:1:req"]


def test_ts_flags_function_name_and_parameters(tmp_path: Path) -> None:
    content = "function cfg(\n  name: string,\n  idx: number,\n): void {\n  run(name, idx);\n}\n"
    path = _ts(tmp_path, content)
    assert _flagged(path) == [f"ABBREV:{path}:1:cfg", f"ABBREV:{path}:3:idx"]


def test_ts_flags_method_name_and_parameter(tmp_path: Path) -> None:
    content = "class Handler {\n  handle(req: Request) {\n    return req;\n  }\n}\n"
    path = _ts(tmp_path, content)
    assert _flagged(path) == [f"ABBREV:{path}:2:req"]


def test_ts_flags_arrow_parameters_once(tmp_path: Path) -> None:
    content = "const handle = (evt: Event) => {\n  run(evt);\n};\nitems.forEach(res => run(res));\n"
    path = _ts(tmp_path, content)
    assert _flagged(path) == [f"ABBREV:{path}:1:evt", f"ABBREV:{path}:4:res"]


def test_ts_flags_single_parameter_arrow_assigned_to_const(tmp_path: Path) -> None:
    path = _ts(tmp_path, "const handle = evt => {\n  run(evt);\n};\n")
    assert _flagged(path) == [f"ABBREV:{path}:1:evt"]


def test_ts_flags_catch_binding(tmp_path: Path) -> None:
    path = _ts(tmp_path, "try {\n  run();\n} catch (err) {\n  report(err);\n}\n")
    assert _flagged(path) == [f"ABBREV:{path}:3:err"]


def test_ts_ignores_names_inside_strings_and_comments(tmp_path: Path) -> None:
    path = _ts(tmp_path, "const message = 'const cfg = 1';\n// const err = 2\n")
    assert _flagged(path) == []


def test_ts_does_not_flag_property_names(tmp_path: Path) -> None:
    path = _ts(tmp_path, "const settings = {\n  props: () => {\n    return null;\n  },\n};\n")
    assert _flagged(path) == []


def test_ts_unreadable_file_reports_parse_error(tmp_path: Path) -> None:
    path = tmp_path / "binary.ts"
    path.write_bytes(b"\xff\xfe\x00")
    assert _flagged(path)[0].startswith(f"PARSE_ERROR:{path}:")


def test_scan_file_dispatches_every_typescript_suffix(tmp_path: Path) -> None:
    for suffix in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"):
        path = _ts(tmp_path, "const cfg = 1;\n", f"sample{suffix}")
        assert _scan_file(path, _DENY, _ALLOW, {}, 2) == [f"ABBREV:{path}:1:cfg"]


def test_main_exits_1_for_typescript_finding(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = _ts(tmp_path, "const res = fetch(address);\n", "page.tsx")
    monkeypatch.setattr(sys, "argv", ["check-abbrev", str(path)])
    with pytest.raises(SystemExit) as raised:
        main()
    assert raised.value.code == 1


def test_tsx_names_are_the_same_with_url_in_text(tmp_path: Path) -> None:
    for text in ("example", "https://example.com"):
        path = _ts(tmp_path, f"const view = <p>{text} {{items.map((res) => <b>{{res}}</b>)}}</p>;\n", "view.tsx")
        assert _flagged(path) == [f"ABBREV:{path}:1:res"]

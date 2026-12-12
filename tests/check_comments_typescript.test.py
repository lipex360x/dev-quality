from __future__ import annotations

import sys
import textwrap
from pathlib import Path

import pytest
from check_comments import check_typescript_file, main


def _ts(tmp_path: Path, content: str, name: str = "sample.ts") -> Path:
    path = tmp_path / name
    path.write_text(textwrap.dedent(content), encoding="utf-8")
    return path


def test_ts_clean_file_has_no_findings(tmp_path: Path) -> None:
    assert check_typescript_file(_ts(tmp_path, "const total = 1;\n")) == []


def test_ts_line_comment_flagged_with_path_and_line(tmp_path: Path) -> None:
    path = _ts(tmp_path, "const total = 1;\n// explain total\n")
    assert check_typescript_file(path) == [f"COMMENT:{path}:2:// explain total"]


def test_ts_trailing_comment_flagged(tmp_path: Path) -> None:
    path = _ts(tmp_path, "const total = 1; // note\n")
    assert check_typescript_file(path) == [f"COMMENT:{path}:1:// note"]


def test_ts_block_comment_flagged_with_first_line(tmp_path: Path) -> None:
    path = _ts(tmp_path, "/* first\n   second */\nconst total = 1;\n")
    assert check_typescript_file(path) == [f"COMMENT:{path}:1:/* first"]


def test_ts_url_in_string_not_flagged(tmp_path: Path) -> None:
    path = _ts(tmp_path, 'const address = "https://example.com";\n')
    assert check_typescript_file(path) == []


def test_ts_markers_in_template_and_regex_not_flagged(tmp_path: Path) -> None:
    path = _ts(tmp_path, "const address = `https://${host}`;\nconst pattern = /\\/\\*/;\n")
    assert check_typescript_file(path) == []


@pytest.mark.parametrize(
    "exception",
    [
        "#!/usr/bin/env node",
        '/// <reference types="next" />',
        "// @ts-check",
        "/** @type {import('next').NextConfig} */",
        "// @ts-expect-error legacy typing gap in vendor module",
        "// eslint-disable-next-line no-console",
        "/* eslint-disable */",
        "// oxlint-disable-next-line no-console",
        "/* oxlint-enable */",
        "// @ts-ignore",
        "// @ts-nocheck",
    ],
)
def test_ts_exception_allowed_but_next_comment_flagged(tmp_path: Path, exception: str) -> None:
    path = _ts(tmp_path, f"{exception}\n// regular comment\nconst total = 1;\n")
    assert check_typescript_file(path) == [f"COMMENT:{path}:2:// regular comment"]


def test_ts_multi_line_jsdoc_type_flagged(tmp_path: Path) -> None:
    path = _ts(tmp_path, "/**\n * @type {Config}\n */\nconst settings = {};\n")
    assert check_typescript_file(path) == [f"COMMENT:{path}:1:/**"]


def test_ts_unreadable_file_reports_parse_error(tmp_path: Path) -> None:
    path = tmp_path / "binary.ts"
    path.write_bytes(b"\xff\xfe\x00")
    assert check_typescript_file(path)[0].startswith(f"PARSE_ERROR:{path}:")


def test_main_dispatches_every_typescript_suffix(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for suffix in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"):
        path = _ts(tmp_path, "// note\n", f"sample{suffix}")
        monkeypatch.setattr(sys, "argv", ["check-comments", str(path)])
        with pytest.raises(SystemExit) as raised:
            main()
        assert raised.value.code == 1


@pytest.mark.parametrize("name", ["footer.tsx", "footer.jsx"])
def test_jsx_text_with_url_not_flagged(tmp_path: Path, name: str) -> None:
    content = """\
        export function Footer(): JSX.Element {
          return (
            <p>
              Visit https://example.com for details
            </p>
          );
        }
        """
    assert check_typescript_file(_ts(tmp_path, content, name)) == []


@pytest.mark.parametrize("name", ["inline.tsx", "inline.jsx"])
def test_jsx_text_with_url_on_one_line_not_flagged(tmp_path: Path, name: str) -> None:
    content = """\
        export function Inline(): JSX.Element {
          return <a href="https://example.com">https://example.com</a>;
        }
        """
    assert check_typescript_file(_ts(tmp_path, content, name)) == []


def test_jsx_block_marker_in_text_not_flagged(tmp_path: Path) -> None:
    assert check_typescript_file(_ts(tmp_path, "const glob = <code>src/*.ts and lib/*</code>;\n", "glob.tsx")) == []


def test_jsx_braced_and_code_comments_flagged(tmp_path: Path) -> None:
    content = """\
        // before
        const view = (
          <p>
            https://example.com {/* inside */}
          </p>
        ); // after
        """
    path = _ts(tmp_path, content, "view.tsx")
    assert check_typescript_file(path) == [
        f"COMMENT:{path}:1:// before",
        f"COMMENT:{path}:4:/* inside */",
        f"COMMENT:{path}:6:// after",
    ]


def test_tsx_comparison_and_generic_call_comments_flagged(tmp_path: Path) -> None:
    content = """\
        const bigger = first > second; // comparison
        const state = useState<string>(""); // generic call
        const same = <Value,>(value: Value): Value => value; // generic arrow
        """
    path = _ts(tmp_path, content, "generic.tsx")
    assert check_typescript_file(path) == [
        f"COMMENT:{path}:1:// comparison",
        f"COMMENT:{path}:2:// generic call",
        f"COMMENT:{path}:3:// generic arrow",
    ]

from __future__ import annotations

import io
import re
import sys
import tokenize
from pathlib import Path

from ts_source import has_jsx, is_typescript, mask

_SUPPRESSION = re.compile(r"#\s*(noqa|nosec)\b")
_TS_SUPPRESSION = re.compile(
    r"^(?://|/\*)\s*(?:(?:eslint|oxlint)-disable(?:-next-line|-line)?\b|@ts-(?:ignore|nocheck)\b"
    r"|@ts-expect-error(?![\s:-]*\w))"
)


def _check_typescript(path: Path, source: str) -> list[str]:
    return [
        f"NOQA:{path}:{comment.line}:{comment.text.strip()}"
        for comment in mask(source, has_jsx(path)).comments
        if _TS_SUPPRESSION.match(comment.text)
    ]


def check_file(path: Path) -> list[str]:
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    if is_typescript(path):
        return _check_typescript(path, source)
    if path.suffix == ".py":
        return _check_python(path, source)
    return []


def _check_python(path: Path, source: str) -> list[str]:
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    except (tokenize.TokenError, SyntaxError):
        return []
    findings: list[str] = []
    for token_type, token_string, token_start, _, _ in tokens:
        if token_type != tokenize.COMMENT:
            continue
        if _SUPPRESSION.search(token_string):
            line_number = token_start[0]
            findings.append(f"NOQA:{path}:{line_number}:{token_string.strip()}")
    return findings


def main() -> None:
    files = [Path(argument) for argument in sys.argv[1:]]
    findings: list[str] = []
    for file_path in files:
        findings.extend(check_file(file_path))
    for finding in findings:
        print(finding)
    sys.exit(1 if findings else 0)


if __name__ == "__main__":
    main()

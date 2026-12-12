from __future__ import annotations

import re
from pathlib import Path
from typing import NamedTuple

TS_SUFFIXES = frozenset([".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"])
_JSX_SUFFIXES = frozenset([".tsx", ".jsx"])

_IDENTIFIER = r"[A-Za-z_$][\w$]*"
_IDENTIFIER_CHARS = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_$")
_EXPRESSION_PREFIX_CHARS = frozenset("(,=:[!&|?{};+-*%<>~^")
_EXPRESSION_PREFIX_WORDS = frozenset(
    [
        "return",
        "typeof",
        "case",
        "default",
        "do",
        "else",
        "in",
        "of",
        "new",
        "delete",
        "void",
        "throw",
        "yield",
        "await",
    ]
)
_JSX_START_RE = re.compile(r"<[A-Za-z_$>]")
_OPENERS = {"(": ")", "[": "]", "{": "}"}
_CLOSERS = frozenset(_OPENERS.values())
_KEYWORDS = frozenset(
    ["if", "for", "while", "switch", "catch", "function", "return", "with", "do", "typeof", "new", "await", "super"]
)
_MODIFIERS = r"(?:(?:export|default|public|private|protected|static|async|readonly|override|abstract|get|set)\s+)*"
_GENERIC = r"(?:<[^>(\n]*>\s*)?"

_FUNCTION_RE = re.compile(rf"\bfunction\b\s*\*?\s*({_IDENTIFIER})\s*{_GENERIC}\(")
_VARIABLE_RE = re.compile(
    rf"\b(?:const|let|var)\s+({_IDENTIFIER})\s*(?::[^=;]+)?=\s*(?:async\s+)?"
    rf"(function\b\s*\*?\s*(?:{_IDENTIFIER})?\s*)?{_GENERIC}(\(|{_IDENTIFIER}\s*=>)"
)
_METHOD_RE = re.compile(rf"^[ \t]*{_MODIFIERS}\*?\s*({_IDENTIFIER})\s*\??\s*{_GENERIC}\(", re.MULTILINE)
_PROPERTY_RE = re.compile(rf"^[ \t]*{_MODIFIERS}({_IDENTIFIER})\s*[:=]\s*(?:async\s+)?{_GENERIC}\(", re.MULTILINE)
_ARROW_AFTER_PARAMETERS_RE = re.compile(r"\s*(?::[^\n;]*?)?=>\s*")
_BODY_AT_LINE_END_RE = re.compile(r"\s*(?::[^\n;]*?)?\{[ \t]*$", re.MULTILINE)
_BODY_OPEN_RE = re.compile(r"\{[ \t]*$", re.MULTILINE)
_DECLARATION_RE = re.compile(r"\b(?:const|let|var)\s+|\bcatch\s*\(\s*")
_TARGET_RE = re.compile(
    rf"\s*(?:(?:public|private|protected|readonly|override)\s+)*(?:\.\.\.)?\s*(?:([{{\[])|({_IDENTIFIER}))"
)


class Comment(NamedTuple):
    line: int
    text: str


class Masked(NamedTuple):
    code: str
    comments: tuple[Comment, ...]


class TsFunction(NamedTuple):
    name: str
    kind: str
    start: int
    parameters: tuple[int, int] | None
    end: int | None


def is_typescript(path: Path) -> bool:
    return path.suffix in TS_SUFFIXES


def has_jsx(path: Path) -> bool:
    return path.suffix in _JSX_SUFFIXES


def line_at(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


class _Lexer:
    def __init__(self, source: str, jsx: bool) -> None:
        self.source = source
        self.jsx = jsx
        self.output = list(source)
        self.comments: list[Comment] = []
        self.position = 0
        self.brace_depth = 0
        self.template_depths: list[int] = []
        self.rejected_elements: set[int] = set()

    def run(self) -> Masked:
        if self.source.startswith("#!"):
            self._comment_until(self._line_end(0))
        while self.position < len(self.source):
            self._step()
        return Masked("".join(self.output), tuple(self.comments))

    def _peek(self, distance: int = 0) -> str:
        return self.source[self.position + distance : self.position + distance + 1]

    def _line_end(self, start: int) -> int:
        end = self.source.find("\n", start)
        return len(self.source) if end == -1 else end

    def _blank(self, start: int, end: int) -> None:
        for index in range(start, min(end, len(self.source))):
            if self.output[index] != "\n":
                self.output[index] = " "

    def _comment_until(self, end: int) -> None:
        start = self.position
        self.comments.append(Comment(line_at(self.source, start), self.source[start:end]))
        self._blank(start, end)
        self.position = end

    def _comment(self) -> bool:
        pair = self.source[self.position : self.position + 2]
        if pair == "//":
            self._comment_until(self._line_end(self.position))
        elif pair == "/*":
            end = self.source.find("*/", self.position + 2)
            self._comment_until(len(self.source) if end == -1 else end + 2)
        return pair in ("//", "/*")

    def _step(self) -> None:
        if self._comment() or self._element():
            return
        if self._peek() in "'\"":
            self._string(self._peek())
        elif self._peek() == "`":
            self.position += 1
            self._template_text()
        elif self._peek() == "/" and self._expression_allowed():
            self._regex()
        else:
            self._code_char(self._peek())

    def _code_char(self, char: str) -> None:
        self.position += 1
        if char == "{":
            self.brace_depth += 1
        elif char == "}" and self.template_depths and self.template_depths[-1] == self.brace_depth:
            self.template_depths.pop()
            self._template_text()
        elif char == "}":
            self.brace_depth -= 1

    def _string(self, quote: str) -> None:
        self.position += 1
        while self.position < len(self.source):
            char = self._peek()
            if char in (quote, "\n"):
                self.position += 1 if char == quote else 0
                return
            width = 2 if char == "\\" else 1
            self._blank(self.position, self.position + width)
            self.position += width

    def _template_text(self) -> None:
        while self.position < len(self.source):
            char = self._peek()
            if char == "`":
                self.position += 1
                return
            if char == "$" and self._peek(1) == "{":
                self.template_depths.append(self.brace_depth)
                self.position += 2
                return
            width = 2 if char == "\\" else 1
            self._blank(self.position, self.position + width)
            self.position += width

    def _element(self) -> bool:
        start = self.position
        if not self._element_allowed():
            return False
        brace_depth, comment_count, template_count = self.brace_depth, len(self.comments), len(self.template_depths)
        if self._element_tree():
            return True
        self.rejected_elements.add(start)
        self.output[start : self.position] = self.source[start : self.position]
        del self.comments[comment_count:]
        del self.template_depths[template_count:]
        self.position, self.brace_depth = start, brace_depth
        return False

    def _element_allowed(self) -> bool:
        return (
            self.jsx
            and self.position not in self.rejected_elements
            and _JSX_START_RE.match(self.source, self.position) is not None
            and self._expression_allowed()
        )

    def _element_tree(self) -> bool:
        depth = 0
        while self.position < len(self.source):
            char = self._peek()
            if char == "<":
                depth += self._tag()
                if depth == 0:
                    return True
            elif char == "{":
                self._braced_code()
            elif char in ">}":
                return False
            else:
                self._blank(self.position, self.position + 1)
                self.position += 1
        return False

    def _tag(self) -> int:
        closing = self.source.startswith("</", self.position)
        angle_depth = 0
        while self.position < len(self.source):
            char, previous = self._peek(), self.output[self.position - 1]
            self._tag_part(char)
            if char == "<":
                angle_depth += 1
            elif char == ">" and previous != "=":
                angle_depth -= 1
            if angle_depth == 0:
                return -1 if closing else int(previous != "/")
        return 1

    def _tag_part(self, char: str) -> None:
        if self._comment():
            return
        if char in "'\"":
            end = self.source.find(char, self.position + 1)
            end = len(self.source) if end == -1 else end
            self._blank(self.position + 1, end)
            self.position = end + 1
        elif char == "{":
            self._braced_code()
        else:
            self.position += 1

    def _braced_code(self) -> None:
        outer_depth = self.brace_depth
        self._code_char("{")
        while self.position < len(self.source) and self.brace_depth > outer_depth:
            self._step()

    def _previous_significant(self) -> int:
        index = self.position - 1
        while index >= 0 and self.output[index].isspace():
            index -= 1
        return index

    def _expression_allowed(self) -> bool:
        index = self._previous_significant()
        if index < 0 or self.output[index] in _EXPRESSION_PREFIX_CHARS:
            return True
        start = index
        while start >= 0 and self.output[start] in _IDENTIFIER_CHARS:
            start -= 1
        return "".join(self.output[start + 1 : index + 1]) in _EXPRESSION_PREFIX_WORDS

    def _regex(self) -> None:
        self.position += 1
        in_class = False
        while self.position < len(self.source):
            char = self._peek()
            if char == "\n":
                return
            if char == "/" and not in_class:
                self.position += 1
                return
            if char in "[]":
                in_class = char == "["
            width = 2 if char == "\\" else 1
            self._blank(self.position, self.position + width)
            self.position += width


def mask(source: str, jsx: bool = False) -> Masked:
    return _Lexer(source, jsx).run()


def closing_index(code: str, open_index: int) -> int | None:
    stack: list[str] = []
    for index in range(open_index, len(code)):
        char = code[index]
        if char in _OPENERS:
            stack.append(_OPENERS[char])
        elif char in _CLOSERS:
            stack.pop()
            if not stack:
                return index
    return None


def _opening_index(code: str, close_index: int) -> int | None:
    depth = 0
    for index in range(close_index, -1, -1):
        char = code[index]
        if char in _CLOSERS:
            depth += 1
        elif char in _OPENERS:
            depth -= 1
            if depth == 0:
                return index
    return None


def _body_end(code: str, body_start: int) -> int | None:
    if body_start < len(code) and code[body_start] in "({":
        return closing_index(code, body_start)
    return None


def _skip_spaces(code: str, index: int) -> int:
    while index < len(code) and code[index].isspace():
        index += 1
    return index


def _brace_body_end(code: str, parameters_close: int) -> int | None:
    body = _BODY_OPEN_RE.search(code, parameters_close)
    if body is None or ";" in code[parameters_close : body.start()]:
        return None
    return closing_index(code, body.start())


def _function_declarations(code: str) -> list[TsFunction]:
    functions: list[TsFunction] = []
    for match in _FUNCTION_RE.finditer(code):
        parameters_open = match.end() - 1
        parameters_close = closing_index(code, parameters_open)
        end = _brace_body_end(code, parameters_close) if parameters_close is not None else None
        if parameters_close is None or end is None:
            continue
        functions.append(
            TsFunction(match.group(1), "function", match.start(), (parameters_open, parameters_close), end)
        )
    return functions


def _variable_function(code: str, match: re.Match[str]) -> TsFunction | None:
    name, keyword, opener = match.group(1), match.group(2), match.group(3)
    if opener != "(":
        return TsFunction(name, "variable", match.start(), None, _body_end(code, _skip_spaces(code, match.end())))
    parameters_open = match.end() - 1
    parameters_close = closing_index(code, parameters_open)
    if parameters_close is None:
        return None
    parameters = (parameters_open, parameters_close)
    if keyword:
        return TsFunction(name, "variable", match.start(), parameters, _brace_body_end(code, parameters_close))
    arrow = _ARROW_AFTER_PARAMETERS_RE.match(code, parameters_close + 1)
    if arrow is None:
        return None
    return TsFunction(name, "variable", match.start(), parameters, _body_end(code, arrow.end()))


def _variable_functions(code: str) -> list[TsFunction]:
    found = (_variable_function(code, match) for match in _VARIABLE_RE.finditer(code))
    return [function for function in found if function is not None]


def _method_functions(code: str) -> list[TsFunction]:
    functions: list[TsFunction] = []
    for match in _METHOD_RE.finditer(code):
        name = match.group(1)
        parameters_open = match.end() - 1
        parameters_close = closing_index(code, parameters_open)
        if name in _KEYWORDS or parameters_close is None:
            continue
        body = _BODY_AT_LINE_END_RE.match(code, parameters_close + 1)
        if body is None:
            continue
        end = closing_index(code, code.rindex("{", body.start(), body.end()))
        functions.append(TsFunction(name, "method", match.start(), (parameters_open, parameters_close), end))
    return functions


def _property_functions(code: str) -> list[TsFunction]:
    functions: list[TsFunction] = []
    for match in _PROPERTY_RE.finditer(code):
        parameters_open = match.end() - 1
        parameters_close = closing_index(code, parameters_open)
        arrow = _ARROW_AFTER_PARAMETERS_RE.match(code, parameters_close + 1) if parameters_close is not None else None
        if parameters_close is None or arrow is None:
            continue
        end = _body_end(code, arrow.end())
        functions.append(
            TsFunction(match.group(1), "property", match.start(), (parameters_open, parameters_close), end)
        )
    return functions


def find_functions(code: str) -> list[TsFunction]:
    by_parameters: dict[int, TsFunction] = {}
    finders = (_variable_functions, _function_declarations, _method_functions, _property_functions)
    for finder in finders:
        for function in finder(code):
            key = function.parameters[0] if function.parameters else function.start
            by_parameters.setdefault(key, function)
    return sorted(by_parameters.values(), key=lambda function: function.start)


def _identifier_start(code: str, last: int) -> int:
    start = last
    while start > 0 and code[start - 1] in _IDENTIFIER_CHARS:
        start -= 1
    return start


def _arrow_parameters(code: str, arrow_start: int) -> list[tuple[str, int]]:
    index = arrow_start - 1
    while index >= 0 and code[index].isspace():
        index -= 1
    if index < 0:
        return []
    if code[index] == ")":
        opening = _opening_index(code, index)
        return parameter_names(code, opening, index) if opening is not None else []
    if code[index] not in _IDENTIFIER_CHARS:
        return []
    start = _identifier_start(code, index)
    if code[:start].rstrip().endswith(":"):
        return []
    return [(code[start : index + 1], start)]


def arrow_parameter_names(code: str) -> list[tuple[str, int]]:
    names: list[tuple[str, int]] = []
    for arrow in re.finditer(r"=>", code):
        names.extend(_arrow_parameters(code, arrow.start()))
    return names


def _split_top_level(code: str, start: int, end: int) -> list[tuple[int, int]]:
    segments: list[tuple[int, int]] = []
    depth = 0
    segment_start = start
    for index in range(start, end):
        char = code[index]
        if char in "([{<":
            depth += 1
        elif char in ")]}" or (char == ">" and code[index - 1] != "="):
            depth -= 1
        elif char == "," and depth == 0:
            segments.append((segment_start, index))
            segment_start = index + 1
    segments.append((segment_start, end))
    return segments


def _top_level_char(code: str, start: int, end: int, target: str) -> int | None:
    depth = 0
    for index in range(start, end):
        char = code[index]
        if char in "([{<":
            depth += 1
        elif char in ")]}" or (char == ">" and code[index - 1] != "="):
            depth -= 1
        elif char == target and depth == 0 and code[index + 1 : index + 2] != ">":
            return index
    return None


def _target_names(code: str, start: int, end: int) -> list[tuple[str, int]]:
    target = _TARGET_RE.match(code, start, end)
    if target is None:
        return []
    if target.group(1):
        pattern_open = target.start(1)
        close = closing_index(code, pattern_open)
        return _pattern_names(code, pattern_open + 1, close) if close is not None else []
    if target.group(2) == "this":
        return []
    return [(target.group(2), target.start(2))]


def _pattern_names(code: str, start: int, end: int) -> list[tuple[str, int]]:
    names: list[tuple[str, int]] = []
    for segment_start, segment_end in _split_top_level(code, start, end):
        default = _top_level_char(code, segment_start, segment_end, "=")
        element_end = default if default is not None else segment_end
        colon = _top_level_char(code, segment_start, element_end, ":")
        element_start = colon + 1 if colon is not None else segment_start
        names.extend(_target_names(code, element_start, element_end))
    return names


def parameter_names(code: str, open_index: int, close_index: int) -> list[tuple[str, int]]:
    names: list[tuple[str, int]] = []
    for segment_start, segment_end in _split_top_level(code, open_index + 1, close_index):
        names.extend(_target_names(code, segment_start, segment_end))
    return names


def declared_names(code: str) -> list[tuple[str, int]]:
    names: list[tuple[str, int]] = []
    for match in _DECLARATION_RE.finditer(code):
        names.extend(_target_names(code, match.end(), len(code)))
    return names

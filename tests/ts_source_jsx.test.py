from __future__ import annotations

from pathlib import Path

import pytest
from ts_source import Comment, has_jsx, mask


def _comment_texts(source: str) -> list[str]:
    return [comment.text for comment in mask(source, jsx=True).comments]


def test_has_jsx_accepts_only_tsx_and_jsx() -> None:
    accepted = [suffix for suffix in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs") if has_jsx(Path(f"file{suffix}"))]
    assert accepted == [".tsx", ".jsx"]


def test_text_is_masked_and_tags_are_kept() -> None:
    source = 'const link = <a href="https://one.com">https://two.com</a>;\n'
    masked = mask(source, jsx=True)
    assert masked.comments == ()
    assert masked.code == f'const link = <a href="{" " * 15}">{" " * 15}</a>;\n'


def test_text_is_code_without_the_jsx_option() -> None:
    assert mask("const link = <a>https://two.com</a>;\n").comments == (Comment(1, "//two.com</a>;"),)


def test_text_keeps_newlines_and_comment_lines() -> None:
    masked = mask("const view = (\n  <p>\n    https://one.com\n  </p>\n); // end\n", jsx=True)
    assert masked.comments == (Comment(5, "// end"),)
    assert masked.code.count("\n") == 5


@pytest.mark.parametrize(
    "element",
    [
        "<>https://one.com</>",
        "<ui.Link>https://one.com</ui.Link>",
        "<p>one<br/>https://one.com</p>",
        "<p><b>one</b> https://one.com</p>",
        "<p>Don't open https://one.com</p>",
        "<p>a ` tick https://one.com</p>",
        "<p>{name} https://one.com</p>",
        "<p>{list.map((item) => <b>https://{item}</b>)} https://one.com</p>",
        "<p>{`${<b>https://one.com</b>}`} https://one.com</p>",
        "<p onClick={() => { run(); }}>https://one.com</p>",
        "<p title='>'>https://one.com</p>",
        '<p title="one\n  https://two.com">https://one.com</p>',
        '<p title="C:\\">https://one.com</p>',
        "<Select<Map<string, () => void>> first />",
        "<Select<string> first>https://one.com</Select>",
        "<Row icon=<b>one</b>>https://one.com</Row>",
        "<p /* closed /*/>https://one.com</p>",
    ],
)
def test_comment_after_element_is_the_last_one_found(element: str) -> None:
    source = f"const view = {element}; // end\n"
    masked = mask(source, jsx=True)
    assert [comment.text for comment in masked.comments if "closed" not in comment.text] == ["// end"]
    assert masked.code.rstrip().endswith(">;")
    assert len(masked.code) == len(source)


@pytest.mark.parametrize(
    "prefix", ["return ", "export default ", "const view = ", "run(", "() => ", "ready && ", "ready ? one : ", ""]
)
def test_element_is_found_in_expression_position(prefix: str) -> None:
    assert _comment_texts(f"{prefix}<p>https://one.com</p>\n") == []


def test_comments_inside_tag_and_braces_are_collected() -> None:
    source = "const view = (\n  <p // first\n    /* second */ id={1 /* third */}>\n    {/* fourth */}\n  </p>\n);\n"
    assert _comment_texts(source) == ["// first", "/* second */", "/* third */", "/* fourth */"]


@pytest.mark.parametrize(
    "code",
    [
        "const same = <Value,>(value: Value): Value => value;",
        "const same = <Value extends { id: string }>({ id }: Value) => `${id}`;",
        "type Same = <Value>(value: Value /* inner */) => Value;",
        "interface Same { <Value>(value: Value): Value; }",
        "const bigger = first > second;",
        "const smaller = first <second;",
        "const smaller = (first) < second;",
        "const state = useState<string>('');",
        "const shifted = first << second;",
    ],
)
def test_code_that_is_not_jsx_is_read_as_before(code: str) -> None:
    source = f"{code} // note\nconst view = <p>one</p>; // end\n"
    lines = mask(source, jsx=True).code.splitlines()
    assert _comment_texts(source)[-2:] == ["// note", "// end"]
    assert lines[0] == mask(source).code.splitlines()[0]
    assert len(_comment_texts(source)) == 2 + code.count("/*")


@pytest.mark.parametrize("source", ["const view = <p>one // note", "const view = <p>{one // note", "run(<p // note"])
def test_unterminated_element_is_read_as_code(source: str) -> None:
    masked = mask(source, jsx=True)
    assert masked.comments == (Comment(1, "// note"),)
    assert masked.code.rstrip() == source.removesuffix("// note").rstrip()


def test_unterminated_attribute_string_is_read_as_code() -> None:
    masked = mask('const view = <p title="one\nlet other = 1; // note\n', jsx=True)
    assert masked.comments == (Comment(2, "// note"),)


def test_template_is_closed_after_a_rejected_element() -> None:
    source = "const text = `${<Value,>(value: Value) => `${value}`} // text`; // note\n"
    assert _comment_texts(source) == ["// note"]

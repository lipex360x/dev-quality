from __future__ import annotations

from pathlib import Path

from ts_source import (
    Comment,
    arrow_parameter_names,
    closing_index,
    declared_names,
    find_functions,
    is_typescript,
    line_at,
    mask,
    parameter_names,
)


def test_is_typescript_accepts_every_supported_suffix() -> None:
    for suffix in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"):
        assert is_typescript(Path(f"file{suffix}"))


def test_is_typescript_rejects_python() -> None:
    assert not is_typescript(Path("file.py"))


def test_line_at_counts_newlines_before_offset() -> None:
    assert line_at("a\nb\nc", 4) == 3


def test_mask_keeps_length_and_newlines() -> None:
    source = 'const name = "value";\n// note\nlet other = 1;\n'
    masked = mask(source)
    assert len(masked.code) == len(source)
    assert masked.code.count("\n") == source.count("\n")


def test_mask_collects_line_comment() -> None:
    masked = mask("const total = 1; // trailing note\n")
    assert masked.comments == (Comment(1, "// trailing note"),)
    assert "trailing" not in masked.code


def test_mask_collects_block_comment_at_start_line() -> None:
    masked = mask("let value = 1;\n/* first\n second */\nlet other = 2;\n")
    assert masked.comments == (Comment(2, "/* first\n second */"),)
    assert masked.code.count("\n") == 4


def test_mask_unterminated_block_comment_runs_to_end() -> None:
    masked = mask("let value = 1;\n/* open")
    assert masked.comments == (Comment(2, "/* open"),)


def test_mask_line_comment_at_end_without_newline() -> None:
    masked = mask("let value = 1; // last")
    assert masked.comments == (Comment(1, "// last"),)


def test_mask_ignores_slashes_inside_double_quotes() -> None:
    masked = mask('const address = "https://example.com";\n')
    assert masked.comments == ()
    assert "example" not in masked.code
    assert masked.code.count('"') == 2


def test_mask_handles_escaped_quote_in_single_quotes() -> None:
    masked = mask("const text = 'it\\'s // fine';\n")
    assert masked.comments == ()


def test_mask_unterminated_string_stops_at_newline() -> None:
    masked = mask('const text = "open\n// real\n')
    assert masked.comments == (Comment(2, "// real"),)


def test_mask_ignores_slashes_inside_template_text() -> None:
    masked = mask("const address = `https://${host}/path`;\n")
    assert masked.comments == ()
    assert "${host}" in masked.code
    assert "https" not in masked.code


def test_mask_handles_nested_template_and_braces() -> None:
    source = "const text = `a ${items.map((item) => { return `b ${item}`; })} c // no`;\n"
    masked = mask(source)
    assert masked.comments == ()
    assert "return" in masked.code


def test_mask_template_escape_is_masked() -> None:
    masked = mask("const text = `tick \\` // still text`;\n")
    assert masked.comments == ()


def test_mask_comment_inside_template_expression() -> None:
    masked = mask("const text = `${value /* note */}`;\n")
    assert masked.comments == (Comment(1, "/* note */"),)


def test_mask_closing_brace_outside_template() -> None:
    masked = mask("if (ready) {\n  run();\n}\n")
    assert masked.code == "if (ready) {\n  run();\n}\n"


def test_mask_ignores_slashes_inside_regex_literal() -> None:
    masked = mask("const pattern = /\\/\\/ not comment/g;\n")
    assert masked.comments == ()
    assert "not" not in masked.code


def test_mask_regex_with_slash_in_character_class() -> None:
    masked = mask("const pattern = /[/]+/;\nlet other = 1; // real\n")
    assert masked.comments == (Comment(2, "// real"),)


def test_mask_regex_after_keyword() -> None:
    masked = mask("function check() { return /a\\/b/.test(text); }\n")
    assert masked.comments == ()


def test_mask_regex_at_start_of_file() -> None:
    masked = mask("/abc/.test(text);\n")
    assert masked.comments == ()


def test_mask_unterminated_regex_stops_at_newline() -> None:
    masked = mask("const pattern = /open\nlet other = 1; // real\n")
    assert masked.comments == (Comment(2, "// real"),)


def test_mask_division_after_identifier_is_not_regex() -> None:
    masked = mask("const half = total / 2; // note\n")
    assert masked.comments == (Comment(1, "// note"),)


def test_mask_division_after_paren_is_not_regex() -> None:
    masked = mask("const half = (total) / count / 2;\n")
    assert masked.comments == ()
    assert "count" in masked.code


def test_mask_division_after_word_that_is_not_keyword() -> None:
    masked = mask("const half = returned / 2 / 1;\n")
    assert "returned / 2 / 1" in masked.code


def test_mask_records_shebang_as_comment() -> None:
    masked = mask("#!/usr/bin/env node\nconsole.log(1);\n")
    assert masked.comments == (Comment(1, "#!/usr/bin/env node"),)


def test_closing_index_matches_nested_brackets() -> None:
    code = "call(a, [b], { c: (d) })"
    assert closing_index(code, 4) == len(code) - 1


def test_closing_index_returns_none_when_unbalanced() -> None:
    assert closing_index("call(a, b", 4) is None


def _names(code: str) -> list[str]:
    return [function.name for function in find_functions(code)]


def test_find_functions_declaration() -> None:
    code = "export function buildReport(items: Item[]): Report {\n  return run(items);\n}\n"
    functions = find_functions(code)
    assert [function.name for function in functions] == ["buildReport"]
    assert functions[0].kind == "function"
    assert line_at(code, functions[0].end) == 3


def test_find_functions_declaration_without_body() -> None:
    assert _names("declare function load(path: string): void;\n") == []


def test_find_functions_anonymous_function_expression_ignored() -> None:
    assert _names("setTimeout(function () {\n  run();\n}, 10);\n") == []


def test_find_functions_const_arrow_with_block_body() -> None:
    code = "const handleClick = async (event: Event): Promise<void> => {\n  run(event);\n};\n"
    functions = find_functions(code)
    assert [function.name for function in functions] == ["handleClick"]
    assert functions[0].kind == "variable"
    assert line_at(code, functions[0].end) == 3


def test_find_functions_const_arrow_with_parenthesized_body() -> None:
    code = "const Page = () => (\n  <main />\n);\n"
    functions = find_functions(code)
    assert line_at(code, functions[0].end) == 3


def test_find_functions_const_arrow_with_expression_body_has_no_span() -> None:
    functions = find_functions("const double = (value: number) => value * 2;\n")
    assert functions[0].name == "double"
    assert functions[0].end is None


def test_find_functions_const_single_parameter_arrow() -> None:
    functions = find_functions("const double = value => {\n  return value * 2;\n};\n")
    assert functions[0].name == "double"
    assert functions[0].parameters is None


def test_find_functions_const_function_expression() -> None:
    code = "const build = function (items) {\n  return items;\n};\n"
    assert _names(code) == ["build"]


def test_find_functions_const_parenthesized_math_is_not_function() -> None:
    assert _names("const total = (first + second) * 2;\n") == []


def test_find_functions_const_unbalanced_paren_ignored() -> None:
    assert _names("const total = (first + second\n") == []


def test_find_functions_method_in_class() -> None:
    code = "class Store {\n  async loadItems(limit: number): Promise<Item[]> {\n    return [];\n  }\n}\n"
    functions = find_functions(code)
    assert [function.name for function in functions] == ["loadItems"]
    assert functions[0].kind == "method"


def test_find_functions_method_signature_without_body_ignored() -> None:
    assert _names("interface Store {\n  loadItems(limit: number): Item[];\n}\n") == []


def test_find_functions_control_flow_is_not_method() -> None:
    assert _names("if (ready) {\n  run();\n}\nwhile (ready) {\n  run();\n}\n") == []


def test_find_functions_call_statement_is_not_method() -> None:
    assert _names("describe('suite', () => {\n  run();\n});\n") == []


def test_find_functions_property_arrow() -> None:
    code = "class View {\n  handleClick = (event) => {\n    run(event);\n  };\n}\n"
    functions = find_functions(code)
    assert [function.name for function in functions] == ["handleClick"]
    assert functions[0].kind == "property"


def test_find_functions_property_non_arrow_ignored() -> None:
    assert _names("const settings = {\n  total: (first + second) * 2,\n};\n") == []


def test_find_functions_named_function_expression_reported_once() -> None:
    code = "const build = function makeItems(items) {\n  return items;\n};\n"
    assert _names(code) == ["build"]


def _arrow_names(code: str) -> list[str]:
    return [name for name, _ in arrow_parameter_names(code)]


def test_arrow_parameter_names_parenthesized() -> None:
    assert _arrow_names("items.map((item, position) => item)") == ["item", "position"]


def test_arrow_parameter_names_single_identifier() -> None:
    code = "items.map(item => item)"
    assert arrow_parameter_names(code) == [("item", 10)]


def test_arrow_parameter_names_skips_return_type() -> None:
    assert _arrow_names("const run = (): Result => value") == []


def test_arrow_parameter_names_skips_unbalanced() -> None:
    assert _arrow_names("value) => value") == []


def test_arrow_parameter_names_skips_other_tokens() -> None:
    assert _arrow_names("const run = (): Promise<void> => value") == []


def test_arrow_parameter_names_at_start_of_text() -> None:
    assert _arrow_names("=> value") == []


def test_parameter_names_simple_and_typed() -> None:
    code = "(first: string, second = 2, ...rest: number[])"
    names = [name for name, _ in parameter_names(code, 0, len(code) - 1)]
    assert names == ["first", "second", "rest"]


def test_parameter_names_offsets_point_to_names() -> None:
    code = "(first, second)"
    offsets = [offset for _, offset in parameter_names(code, 0, len(code) - 1)]
    assert [code[offset : offset + 5] for offset in offsets] == ["first", "secon"]


def test_parameter_names_skip_modifiers_and_this() -> None:
    code = "(this: Window, private readonly store: Store)"
    names = [name for name, _ in parameter_names(code, 0, len(code) - 1)]
    assert names == ["store"]


def test_parameter_names_ignore_generic_commas() -> None:
    code = "(lookup: Record<Key, Value>, handler: (input: string) => void)"
    names = [name for name, _ in parameter_names(code, 0, len(code) - 1)]
    assert names == ["lookup", "handler"]


def test_parameter_names_destructured_object_and_array() -> None:
    code = "({ title, body: content, nested: { inner }, ...others }: Props, [head, , tail = 1])"
    names = [name for name, _ in parameter_names(code, 0, len(code) - 1)]
    assert names == ["title", "content", "inner", "others", "head", "tail"]


def test_parameter_names_unbalanced_pattern_ignored() -> None:
    code = "({ title"
    assert parameter_names(code, 0, len(code)) == []


def test_parameter_names_empty_list() -> None:
    assert parameter_names("()", 0, 1) == []


def test_parameter_names_skips_non_identifier_segment() -> None:
    code = "(1, valid)"
    names = [name for name, _ in parameter_names(code, 0, len(code) - 1)]
    assert names == ["valid"]


def test_declared_names_simple_and_destructured() -> None:
    code = "const total = 1;\nlet { name, value: amount } = item;\nfor (const [key, entry] of map) {}\n"
    names = [name for name, _ in declared_names(code)]
    assert names == ["total", "name", "amount", "key", "entry"]


def test_declared_names_includes_catch_binding() -> None:
    names = [name for name, _ in declared_names("try {\n  run();\n} catch (error) {\n  report(error);\n}\n")]
    assert names == ["error"]


def test_declared_names_skips_invalid_target() -> None:
    assert declared_names("var = 1;\n") == []


def test_mask_unterminated_string_at_end_of_file() -> None:
    masked = mask('const text = "open')
    assert masked.comments == ()


def test_mask_unterminated_template_at_end_of_file() -> None:
    masked = mask("const text = `open")
    assert masked.comments == ()


def test_mask_unterminated_regex_at_end_of_file() -> None:
    masked = mask("const pattern = /open")
    assert masked.comments == ()


def test_arrow_parameter_names_with_nested_parentheses() -> None:
    assert _arrow_names("run((first = make()) => first)") == ["first"]

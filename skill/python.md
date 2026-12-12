# dev-quality — Python rules

Applies to `.py` files only. General rules (TDD, abbreviations, comments, size limits) are in `./SKILL.md`.

---

## Ruff rules active

| Set | What it checks |
|-----|----------------|
| `E`, `F` | PEP 8 style and undefined names |
| `I` | Import sorting |
| `UP` | Modernise syntax (f-strings, union types, etc.) |
| `B` | Bugbear — likely bugs and bad practices |
| `SIM` | Simplifiable code |
| `RET` | Return statement cleanup |
| `C` | McCabe complexity |
| `S` | Security. S101, S603 and S607 are ignored in every file |
| `N` | Naming conventions |
| `PLR2004` | Magic number comparisons — suppressed in test files |

**Patterns that trigger violations while writing:**

- Nested `with` statements → combine: `with A(), B():` not `with A():\n    with B():`
- f-strings without placeholders → `"text"` not `f"text"`
- Unsorted imports → stdlib first, then third-party, then local; alphabetical within each group
- Mutable defaults → `def f(items: list[str] | None = None)` not `def f(items: list[str] = [])`

---

## Abbreviation allowlist (Python additions)

In addition to the core allowlist (`SKILL.md`), these are always permitted in Python:

`self`, `cls`, `args`, `kwargs`

---

## Comment exceptions (Python)

These are the only allowed comments in `.py` files:

| Allowed | Example |
|---------|---------|
| Type-checker suppressions | `# type: ignore[attr-defined]` |
| Pyright directives | `# pyright: basic` |
| PEP 723 script blocks | `# /// script` … `# ///` |

A shebang and `# pragma: no cover` are reported as comments. Run scripts with `python <file>` or `uv run <file>`, and set coverage exclusions in `[tool.coverage.report] exclude_lines` of `pyproject.toml`.

**`# noqa` and `# nosec` are not allowed inline.** `check-all` does not read `per-file-ignores` or `[tool.bandit]` from `pyproject.toml`, so there is no per-file exception for a ruff or bandit rule. Change the code so that the rule does not fire. The last resort is `skip` in `.dev-quality.yaml`, which turns off the whole tool.

---

## Python config keys (`.dev-quality.yaml`)

| Key | Default | Description |
|---|---|---|
| `python_version` | `"3.11"` | Target version passed to mypy |
| `min_duplicate_lines` | `6` | Minimum lines of similarity to flag as duplicate (`check-duplicate`) |

---

## mypy — strict mode

Every function needs complete type annotations:

```python
def process(items: list[str], limit: int = 10) -> list[str]:
```

No `Any` unless unavoidable. Prefer `object` for genuinely unknown types.

---

## Naming (pylint C0103)

- Variables and arguments: `snake_case`, minimum 3 characters (`check-abbrev`)
- Module constants: `UPPER_CASE`
- Always allowed short names: `i`, `j`, `k`, `_`, `id`, `ok`
- Functions: `snake_case`, minimum 3 characters (`check-abbrev`)
- Classes: `PascalCase`

---

## Duplicate code (`check-duplicate`)

Uses pylint R0801 to detect similar code blocks across production files. Test files are excluded. Runs only when ≥ 2 production files exist. Disable with `skip: [check-duplicate]`.

---

## Semgrep

Runs automatically when the project has `.semgrep/` (directory with `.yml`/`.yaml` rules) or `semgrep.yml`/`semgrep.yaml` at the root. Silently skipped when neither exists or semgrep is not installed. Disable with `skip: [semgrep]` in `.dev-quality.yaml`.

---

## Python self-audit

In addition to the Core self-audit (`SKILL.md`):

5. All nested `with` statements are combined.
6. All imports are sorted and grouped correctly (stdlib → third-party → local).
7. All functions have complete type annotations.
8. No f-strings without placeholders.

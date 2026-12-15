---
name: dev-quality
description: >-
  Rules enforced by dev-quality checkers. Apply while writing code so it passes
  all checks on the first commit — no post-write refactor needed.
  Language-specific rules: ./python.md (Python), ./bash.md (Bash),
  ./typescript.md (TypeScript and JavaScript).
---

# dev-quality — coding rules

## Commands

Run all checkers against a directory:

| Invocation | What it does |
|---|---|
| `check-all .` | Run all checkers against the current directory |
| `check-all /path/to/project` | Run against a specific path |
| `check-all --no-cache .` | Run without ruff/mypy cache |
| `check-all --clear-cache` | Delete the cache (`dev-quality/` in the system temp directory) and exit |

A checker that crashes shows `FAIL   crashed` in the summary, with its traceback above. This is a bug of the checker, not a problem in the code: report it, and do not change the code to make it pass.

Individual file checkers (accept one or more file paths):

| Command | What it checks |
|---|---|
| `check-abbrev <files>` | Abbreviations in identifiers (denylist + short-name detection) |
| `check-comments <files>` | Inline and block comments |
| `check-noqa <files>` | Inline suppressions: `# noqa` and `# nosec` (Python); `oxlint-disable*`, `eslint-disable*`, `@ts-ignore`, `@ts-nocheck` and `@ts-expect-error` without a description (TypeScript). Other files are not checked |
| `check-repeated <files>` | Same value-derivation assignment (`name = pure_expr`, no function calls, container literals, or primitive literals) repeated > `max_line_repetitions` times within a file |
| `check-size <files>` | File and function line limits. Run on its own, it uses a function limit of 80 lines and does not read `.dev-quality.yaml` |
| `check-complexity <files>` | Cyclomatic complexity of Bash functions |

Directory checkers (accept a project root):

| Command | What it checks |
|---|---|
| `check-bash-tests <root>` | Every `.sh` under `scripts/bash/`, outside `hooks/` and `tests/`, has a paired test |
| `check-bash-logs <root>` | Every `.sh` under `scripts/bash/`, outside `hooks/`, `tests/`, and `lib/`, calls `log::init_script` |

Skill installer:

| Invocation | What it does |
|---|---|
| `check-all install-skill --target <dir>` | Install skill files to `<dir>/dev-quality/` and save the path |
| `install-skill --target <dir>` | Same via the standalone command |
| `install-skill` | Update in-place — uses the path saved during the last install |

---

## Active limits

Defaults apply unconditionally. If `.dev-quality.yaml` exists at the project root, its values take precedence.

| Limit | Default |
|-------|---------|
| Lines per file | 800 |
| Lines per test file | 1500 |
| Lines per function | 100 |
| Cyclomatic complexity (Bash) | 6 |
| Line length | 120 |

---

## Abbreviation rules

Two complementary rules run together:

1. **Short-name detection** — any identifier with ≤ 2 characters is flagged unless it is in the allowlist.
2. **Denylist** — specific abbreviations are always flagged regardless of length.

Both rules apply to variable names, function names, parameters, and local variables in all supported languages.

### Denylist

Never use these as identifiers:

| Abbreviation | Use instead |
|---|---|
| `addr` | `address` |
| `arg` | `argument` |
| `arr` | `array` |
| `attr` | `attribute` |
| `auth` | `authentication` |
| `avg` | `average` |
| `btn` | `button` |
| `buf` | `buffer` |
| `cfg` | `config` or `configuration` |
| `cmd` | `command` |
| `cnt` | `count` |
| `col` | `column` or `color` |
| `conn` | `connection` |
| `creds` | `credentials` |
| `ctx` | `context` |
| `db` | `database` |
| `desc` | `description` |
| `dest` | `destination` |
| `dir` | `directory` |
| `doc` | `document` |
| `dst` | `destination` |
| `elem` | `element` |
| `env` | `environment` |
| `err` | `error` |
| `exc` | `exception` |
| `ext` | `extension` |
| `fmt` | `format` |
| `fn` | `function` |
| `func` | `function` |
| `hdr` | `header` |
| `hdrs` | `headers` |
| `idx` | `index` |
| `img` | `image` |
| `impl` | `implementation` |
| `info` | `information` |
| `lst` | `list` |
| `meta` | `metadata` |
| `mod` | `module` |
| `msg` | `message` |
| `num` | `number` |
| `obj` | `object` |
| `opts` | `options` |
| `param` | `parameter` |
| `params` | `parameters` |
| `perm` | `permission` |
| `perms` | `permissions` |
| `pkg` | `package` |
| `prop` | `property` |
| `props` | `properties` |
| `pwd` | `password` |
| `qry` | `query` |
| `qty` | `quantity` |
| `rec` | `record` |
| `ref` | `reference` |
| `req` | `request` |
| `res` | `response` or `result` |
| `resp` | `response` |
| `sep` | `separator` |
| `sess` | `session` |
| `src` | `source` |
| `tbl` | `table` |
| `tkn` | `token` |
| `tmp` | `temporary` |
| `tok` | `token` |
| `uri` | `URI` |
| `url` | `URL` |
| `usr` | `user` |
| `val` | `value` |
| `var` | `variable` |

### Allowlist (always permitted regardless of length)

`i`, `j`, `k`, `_`, `id`, `ok`

- `i`, `j`, `k` — numeric loop counters only, not abbreviations for the item being iterated.
- `id` — database/object identifier convention.
- `ok` — a complete word, not an abbreviation.

For language-specific allowlist additions, see `./python.md`, `./bash.md` or `./typescript.md`.

### Loop variables

Loop variables are **not exempt**. Use the full element name:

```python
for finding in findings:   # correct
for f in findings:         # ABBREV
```

```bash
for candidate in "${candidates[@]}"; do   # correct
for c in "${candidates[@]}"; do           # ABBREV
done
```

---

## Comments

No comments in source files. A shebang is allowed in Bash, TypeScript and JavaScript files, but `check-comments` reports it in a `.py` file.

For language-specific comment exceptions, see `./python.md`, `./bash.md` or `./typescript.md`.

If you feel like writing a comment, rename the variable or extract a function instead.

---

## Repeated lines

The same **value-derivation assignment** must not appear more than `max_line_repetitions` times (default: `2`) inside a single file. A value-derivation assignment is a line of the form `name = expression` where the right-hand side has no function calls, subscripts, container literals, or primitive literals.

**Flagged — `gitignore = project / ".gitignore"` appears 3 times across these functions, extract a helper:**

```python
def is_gitignore_configured(project: Path) -> bool:
    gitignore = project / ".gitignore"
    ...


def generate_gitignore(project: Path) -> None:
    gitignore = project / ".gitignore"
    ...


def remove_gitignore(project: Path) -> None:
    gitignore = project / ".gitignore"
    ...
```

**Refactor:**

```python
def _gitignore_path(project: Path) -> Path:
    return project / ".gitignore"
```

**Skipped (intentional false negatives):**

| Pattern | Example | Why |
|---|---|---|
| Function calls | `data = parse_config()` | Cannot infer purity from text |
| Subscripts | `value = config["key"]` | Often legitimate per-call lookup |
| Container literals | `findings = []`, `headers = {}` | Each instance is a fresh local |
| Object construction | `mock = MagicMock(...)` | New object per call |
| Annotated assignments | `count: int = 5` | Likely declaration, not derivation |
| Primitive literal RHS | `flag = False`, `count = 0`, `state = None` | State resets, not derivations |
| Trailing-comma lines | `value = X,` | Function arguments / multi-line calls |

In tests, prefer `pytest` fixtures over repeating `path = tmp_path / "literal"` across many test functions.

---

## Local overrides (optional)

If `.dev-quality.yaml` exists at the project root, it overrides the defaults above.

```yaml
max_file_lines: 1000
max_test_file_lines: 2000
max_func_lines: 120
max_complexity: 8
line_length: 120
max_line_repetitions: 2
min_line_length: 20
abbrev_min_length: 3
abbrev_allowlist:
  - ok
  - py
  - sh
skip:
  - check-bash-logs
```

`abbrev_allowlist` adds identifiers on top of the built-in allowlist — it does not replace it.

---

## TDD — non-negotiable

**Red → Green → Refactor. No exceptions.**

1. Write the test first.
2. Run it — it **must fail** (red). If it passes without implementation, the test is wrong.
3. Write the minimum implementation to make it pass (green).
4. Refactor if needed, keeping tests green.

Every bug fix starts with a failing test that reproduces the bug before touching any implementation.

Coverage must reach 100% — checkers are small enough to cover fully.

---

## Self-audit before finishing

Before reporting a task as done:

1. No banned abbreviations; no identifiers with ≤ 2 chars unless in the allowlist.
2. No comments (except the allowed exceptions listed above).
3. No function exceeds the active `max_func_lines` limit.
4. No file exceeds the active limit (`max_file_lines` for production, `max_test_file_lines` for test files).

For language-specific self-audit items, see `./python.md`, `./bash.md` or `./typescript.md`.

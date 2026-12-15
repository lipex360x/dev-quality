# Changelog

All notable changes to this project will be documented in this file.

---

## [v0.17.6] - 2026-12-15

### Fixed
- `oxlint` and `oxfmt` hooks: a project that gets these tools from Vite+ (`vite-plus`) can use them (#29). They follow the same rule as `check-all` since v0.17.5. When `node_modules/.bin/oxlint` exists, the `oxlint` hook runs it, else it runs `node_modules/.bin/vp lint` with the same arguments and files. The `oxfmt` hook runs `node_modules/.bin/oxfmt --check`, else `node_modules/.bin/vp fmt --check`. When neither exists, the hook fails with a message that names both paths. Before, both hooks failed with ``Executable `node_modules/.bin/oxlint` not found``. The two hooks now use `language: script` and a small script shipped with the hooks. `knip` and `jscpd` do not change.

---

## [v0.17.5] - 2026-12-15

### Fixed
- `check-all`: a project that gets `oxlint` and `oxfmt` from Vite+ (`vite-plus`) runs them, instead of showing `SKIP   not installed` (#27). pnpm links only the binaries of direct dependencies into `node_modules/.bin/`, so `oxlint` and `oxfmt` are not there. When `node_modules/.bin/oxlint` is missing and `node_modules/.bin/vp` exists, `check-all` runs `vp lint` with the same arguments. In the same way, `vp fmt --check` replaces `oxfmt --check`. The summary keeps the names `oxlint` and `oxfmt`. A project with `oxlint` or `oxfmt` in `node_modules/.bin/` still runs them directly. `knip` and `jscpd` do not change.

---

## [v0.17.4] - 2026-12-15

### Fixed
- `check-noqa`: Bash files no longer crash the checker (#25). It now reads only `.py` files as Python and TypeScript or JavaScript files as TypeScript. Any other file, `.sh` included, gives no finding. Before, every other file was read as Python, and a `case` inside a Bash function raised an `IndentationError`. A `.py` file that Python cannot read (a `SyntaxError`, such as a broken indentation) now gives no finding and no crash.
- `check-all`: a checker that crashes shows `FAIL   crashed` in the summary (#25). Before, each line of the traceback was counted as an issue, for example `FAIL   20 issues`. The traceback is still printed above the summary, and the total of the summary does not count it.

---

## [v0.17.3] - 2026-12-12

### Fixed
- Skill: the rules now say what the checkers do. No checker changed.
  - `python.md`: a shebang and `# pragma: no cover` are reported by `check-comments`. `check-all` does not read `per-file-ignores` or `[tool.bandit]` from `pyproject.toml`. S101, S603 and S607 are ignored in every file. `python_version` is passed to mypy only.
  - `bash.md`: test pairing and log checks apply only under `scripts/bash/`, and the tests are in `scripts/bash/tests/`. The text shows how the complexity is counted, and no longer says that a `case` lowers it.
  - `SKILL.md`: `check-size` on its own uses a function limit of 80 lines. The cache is in the system temp directory, which is not always `/tmp`.

---

## [v0.17.2] - 2026-12-12

### Fixed
- `check-all`: a commit in a linked git worktree checks the same files as a run from the terminal (#20). Before, with the hook pointed at a subfolder (`args: [web]`), the `.gitignore` of the repository root was not read, so every file of `node_modules/` was checked. The file list now ignores `GIT_DIR`, `GIT_WORK_TREE`, `GIT_COMMON_DIR` and `GIT_INDEX_FILE`, which git sets for a hook. A `.gitignore` inside the subfolder is no longer needed.

---

## [v0.17.1] - 2026-12-12

### Fixed
- `check-comments`: `//` and `/*` inside JSX text, such as a URL in `<p>https://example.com</p>`, are no longer reported as comments in `.tsx` and `.jsx` files (#10). `{/* ... */}` inside JSX and comments in normal code are still reported.
- `check-abbrev`, `check-size` and `check-noqa`: JSX text in `.tsx` and `.jsx` files is no longer read as code (#10). Before, a URL, an apostrophe or a backtick in the text could hide the code after it. These checkers can now report problems that were hidden, for example a comment after a closing tag on the same line.

---

## [v0.17.0] - 2026-12-12

### Added
- `check-all`: new key `require_node_tools` in `.dev-quality.yaml` (#12). With `true`, a Node tool (`oxlint`, `oxfmt`, `knip`, `jscpd`) that is not installed in `node_modules/.bin/` shows `FAIL   not installed` and the exit code is 1. A tool listed in `skip` is not required, and a project without TypeScript or JavaScript files is not affected. The default is `false`, which keeps the `SKIP   not installed` row and exit code 0. TypeScript projects should set it to `true`, because pre-commit hides the output of a hook that passes.

---

## [v0.16.2] - 2026-12-12

### Fixed
- `check-all`: the total in the summary adds only the rows that failed (#11). Before, it also added the output lines of tools that passed, such as the bandit report and the pylint score.
- `check-all`: a failing Node tool (`oxlint`, `oxfmt`, `knip`, `jscpd`) shows `FAIL` with no number (#11). The number was a count of output lines, not of findings. When only Node tools fail, the result row also shows `FAIL` with no number. The output of the tool is still printed above the summary.

---

## [v0.16.1] - 2026-12-12

### Fixed
- `check-all`: no longer stops with `FileNotFoundError: 'ruff'` when dev-quality is installed with `uv tool install` (#8). It now looks for `ruff`, `mypy`, `vulture`, `bandit`, `pylint`, `shellcheck` and the custom checkers first in the folder of the running Python interpreter, then in `PATH`. `uvx` and pre-commit runs give the same result as before.

---

## [v0.16.0] - 2026-12-12

### Added
- TypeScript stack (#2). The custom checkers read `.ts`, `.tsx`, `.js`, `.jsx`, `.mjs` and `.cjs` files with a stdlib lexer (`ts_source`) that ignores comment markers inside strings, template literals and regex literals. No Node needed for them.
  - `check-abbrev`: `const`/`let`/`var` names (destructuring included), function and method names, parameters, arrow function parameters and `catch` bindings.
  - `check-comments`: `//` and `/* */` comments. Allowed: shebang, triple-slash directives, `@ts-check`/`@ts-expect-error`/`@ts-ignore`/`@ts-nocheck`, oxlint and ESLint directives and one-line `/** @type {...} */`.
  - `check-noqa`: flags `oxlint-disable*`, `eslint-disable*`, `@ts-ignore`, `@ts-nocheck` and `@ts-expect-error` without a description.
  - `check-size`: file limit and named function limit. `*.test.*`, `*.spec.*` and `__tests__/` use `max_test_file_lines`.
  - `check-repeated`: the Python value-assignment rule. A TypeScript line must declare (`const`, `let`, `var`) or end with `;`, so JSX attributes are never flagged.
- `check-all`: runs the Oxc toolchain from `node_modules/.bin/` of the target project when it has TypeScript files, with the project root as working directory:
  - `oxlint`, with `--type-aware --type-check` when `tsconfig.json` exists: lint rules, type-aware rules and TypeScript compiler errors in one run.
  - `oxfmt --check` on the whole project (TS, JS, CSS, JSON, Markdown).
  - `knip` for unused files, exports and dependencies.
  - `jscpd`, which replaces `check-duplicate` and covers Python, Bash and TypeScript in one pass. `min_duplicate_lines` applies to both.
- `check-all`: a Node tool that is not installed shows `SKIP   not installed` in the summary.
- `skip` accepts `oxlint`, `oxfmt`, `knip` and `jscpd`.
- Pre-commit hooks `oxlint`, `oxfmt`, `knip` and `jscpd` (`language: system`, run the project's own binaries).
- `stacks/typescript/README.md` and `skill/typescript.md`.

### Changed
- `check-abbrev`, `check-comments`, `check-size`, `check-repeated` and `check-all` hooks accept `ts`, `tsx`, `javascript` and `jsx` files. `check-noqa` accepts `python` plus those types.
- The fallback file scan outside a git repo also skips `.next/`, `dist/`, `build/` and `coverage/`.
- Test file detection in `check-size` and `check-all` also matches `*.test.*`, `*.spec.*` and `__tests__/`.

---

## [v0.15.3] — 2026-05-04

### Added
- `check-all`: prints `Version: vX.Y.Z` before the `Cache:` line at the end of every run, making it clear which version of the validator is executing.

---

## [v0.15.2] — 2026-05-04

### Changed
- `check-repeated`: now skips assignments whose RHS is a **primitive literal** (`True`, `False`, `None`, integers, floats — including negatives). Eliminates false positives where the same flag is reset multiple times inside a state machine (e.g., `block_has_refs = False` × 3 within one function). String literal RHS (`API_PREFIX = "https://..."`) remains flagged — strings are still candidates for extraction as module-level constants.

---

## [v0.15.1] — 2026-05-04

### Changed
- `check-repeated`: scope narrowed to **value-derivation assignments only**. Now flags only lines matching `<identifier> = <expr>` where the RHS contains no function calls, subscripts, or container literals (no `(`, `[`, `{`), and the line does not end with `,`. This eliminates false positives from test boilerplate (`monkeypatch: pytest.MonkeyPatch,`), object construction (`mock = MagicMock(...)`), helper calls (`path = write_py(...)`), assertions (`assert ...`), and orchestrator patterns (`findings: list[str] = []`). Default `max_line_repetitions: 2` now usable on real codebases.
- `.dev-quality.yaml`: override reduced from `55` to `20`. Remaining repetitions are legitimate findings — repeated `tmp_path / "literal"` patterns across test functions that should be extracted to pytest fixtures. Tracked as TODO; not part of v0.15.1 scope.

### Documented
- Known limitation: `check-repeated` does not flag repeated function calls (`data = parse_config()` × 3) since string matching cannot infer purity. For cross-file duplicates, use `check-duplicate` (R0801).

---

## [v0.15.0] — 2026-05-04

### Added
- `check-repeated`: new checker for intra-file line repetition. Detects non-trivial lines repeated more than `max_line_repetitions` times within a single file (Python and Bash). Trivial lines (`pass`, `return None`, closing brackets, decorators, comments, docstring content, etc.) are filtered before counting. Config keys in `.dev-quality.yaml`: `max_line_repetitions` (default: `2`) and `min_line_length` (default: `20`). Disable with `skip: [check-repeated]`.
- `.dev-quality.yaml`: `max_line_repetitions: 55` set for this repo. `check_all.py` has 11+ identical boilerplate lines per checker function (architectural constraint — orchestrator can't extract across standalone checkers), and the 1000-line `check_all_main.test.py` has 50+ test functions each with the same fixture setup. Same pattern as `min_duplicate_lines: 20` for `check-duplicate`.

---

## [v0.14.0] — 2026-05-04

### Added
- `check-duplicate`: new checker using pylint R0801 to detect similar code blocks across production Python files. Test files are excluded. Runs only when ≥ 2 production files exist. Configurable via `min_duplicate_lines` in `.dev-quality.yaml` (default: `6`). Disable with `skip: [check-duplicate]`.

---

## [v0.13.2] — 2026-05-04

### Changed
- Default `line_length` changed from `100` to `120` across all layers: `check_all.py` default, `pyproject.toml`, `stacks/python/README.md`, `skill/SKILL.md`, and `README.md` config table.

---

## [v0.13.1] — 2026-05-04

### Changed
- `skill/` directory moved from `stacks/python/checkers/dev_quality_skill/` to the project root — the skill is language-agnostic and should not live inside the Python stack. Package name (`dev_quality_skill`) and all runtime behaviour are unchanged.

---

## [v0.13.0] — 2026-05-04

### Changed
- `SKILL.md` restructured into a language-agnostic Core layer. Python-specific rules moved to `python.md`; Bash-specific rules moved to `bash.md`. Adding a new language means adding a new `.md` file — the Core stays unchanged.
- `SKILL.md` frontmatter simplified to portable-only fields (`name`, `description`). Removed `allowed-tools` and `user-invocable` (Claude Code-only keys that caused VS Code agent warnings and limited portability to other AI tools).
- `install-skill` now copies all `.md` files from the package to `<target>/dev-quality/` instead of only `SKILL.md`. Future language files are installed automatically.
- `pyproject.toml`: package-data changed from `["SKILL.md"]` to `["*.md"]` so new language files are included in the wheel without manual intervention.

---

## [v0.12.1] — 2026-05-04

### Fixed
- `install-skill` was missing from `[project.scripts]` in `pyproject.toml` — the standalone `install-skill` command was not available when installed via `uvx`

---

## [v0.12.0] — 2026-05-04

### Added
- `install-skill`: saves the installation path to `~/.config/dev-quality/skill_path` after every install. Subsequent runs without `--target` read the saved path and update in-place — no need to remember the target directory.
- `check-all install-skill`: inherits the same behavior — `check-all install-skill` without `--target` uses the saved path.
- `install-skill`: new `_config_file()`, `_save_skill_path()`, `_load_skill_path()`, `_resolve_target()` helpers; `main()` accepts optional `config_file` kwarg for testability.

### Changed
- `check_all`: removed `_do_install_skill()` — `_handle_install_skill()` now delegates directly to `install_skill.main()` by setting `sys.argv`.

---

## [v0.11.0] — 2026-05-04

### Added
- `check-size`: test files now use a separate, higher line limit (default 1500) instead of the production file limit (default 800). Detects test files by directory (`tests/`, `test/`), name prefix (`test_*`), or suffix (`*_test.py`, `*.test.py`, `conftest.py`). Controlled via `CHECK_SIZE_MAX_TEST_FILE` env var.
- `check-all`: new `max_test_file_lines` config key in `.dev-quality.yaml` (default `1500`) passed to `check-size` via `CHECK_SIZE_MAX_TEST_FILE`.
- `check-all`: extracted `_build_size_env(config)` helper — consistent with `_build_abbrev_env` pattern.

---

## [v0.10.1] — 2026-05-04

### Fixed
- `check-noqa` was missing from `py-modules` in `pyproject.toml` — the module was not included in the built package
- `check-all`: outdated pre-commit warning now also appears after the summary, so it is not buried at the top of long output

---

## [v0.10.0] — 2026-05-04

### Added
- `check-noqa`: new checker that rejects inline `# noqa` and `# nosec` annotations — use `per-file-ignores` in `pyproject.toml` instead

### Changed
- Moved `S603`/`S607` suppressions from inline `# noqa` to `pyproject.toml` per-file-ignores
- Fixed `_warn_if_precommit_outdated` to catch specific exceptions instead of bare `except Exception`

---

## [v0.9.0] — 2026-05-04

### Added
- `check-all`: prints a `WARNING` when `.pre-commit-config.yaml` is pinned to an older `rev` than the installed version, with a `pre-commit autoupdate` hint

---

## [v0.8.1] — 2026-05-04

### Added
- `check-abbrev`: expanded denylist from 35 to 69 entries — covers common 3–5 char abbreviations that `min_length=2` alone does not catch: `addr`, `arg`, `arr`, `auth`, `avg`, `btn`, `cnt`, `conn`, `creds`, `desc`, `dir`, `hdr`, `hdrs`, `impl`, `info`, `lst`, `meta`, `param`, `params`, `perm`, `perms`, `prop`, `props`, `pwd`, `qry`, `qty`, `rec`, `resp`, `sess`, `tbl`, `tkn`, `tok`, `uri`, `url`

---

## [v0.8.0] — 2026-05-04

### Added
- `check-abbrev`: proactive short-name detection — identifiers with ≤ 2 characters are now flagged by default, not just denylist entries. `min_length` is configurable via `abbrev-rules.yaml` or `CHECK_ABBREV_MIN_LENGTH` env var.
- `check-all`: new `abbrev_min_length` and `abbrev_allowlist` config keys in `.dev-quality.yaml` passed to `check-abbrev` via environment variables.

### Changed
- `_DEFAULT_ALLOWLIST`: removed `io` — it is an abbreviation of Input/Output and should be spelled out.
- Loop variables are not exempt from abbreviation rules — use the full element name (`for finding in findings`, not `for f in findings`).

---

## [v0.7.2] — 2026-05-04

### Fixed
- `release.py`: `_update_readme_version` now also rewrites all `rev: v<old>` references in README examples — they were previously left behind after every version bump

---

## [v0.7.1] — 2026-05-04

### Fixed
- `check_all`: mypy no longer scans test files (`tests/`, `test_*.py`, `*_test.py`, `conftest.py`) — avoids false `[untyped-decorator]` failures in isolated environments where pytest is not installed

---

## [v0.7.0] — 2026-05-01

### Changed
- `release.py` now reads the version from CHANGELOG (source of truth) instead of `pyproject.toml`
- `release.py` now updates `pyproject.toml` and the README badge automatically — no manual edits needed
- New `--release` flag: tag + GitHub Release only created when this flag is passed; default run commits version bump only
- `_commit_readme_version` replaced by `_commit_version_bump` which stages both `pyproject.toml` and `README.md`

---

## [v0.6.1] — 2026-05-01

### Fixed
- `_collect()` no longer includes files that are staged in the git index but deleted from the working tree (`AD` status) — previously caused `PARSE_ERROR` and `READ_ERROR` for non-existent files

---

## [v0.6.0] — 2026-05-01

### Added
- `install-skill` command: copies the bundled `SKILL.md` to any AI assistant's skills directory (`install-skill --target ~/.claude/skills`); defaults to `~/.claude/skills` when `--target` is omitted
- `SKILL.md` bundled as package data in `dev_quality_skill` — full coding rules reference for Claude Code, installable via `/dev-quality` after running `install-skill`

---

## [v0.5.0] — 2026-05-01

### Added
- `semgrep` checker: runs automatically when the target project has a `.semgrep/` directory (with `.yml`/`.yaml` rules) or a `semgrep.yml`/`semgrep.yaml` at root; silently skipped when rules are absent or semgrep is not installed; respectable via `skip: [semgrep]` in `.dev-quality.yaml`
- `PLR2004` (magic value comparisons) now ignored in test files via `--per-file-ignores` for `tests/*.py`, `test_*.py`, and `*_test.py` patterns

---

## [v0.4.0] — 2026-05-01

### Added
- `--clear-cache` flag: removes `/tmp/dev-quality/` and exits
- `--no-cache` flag: disables ruff and mypy caching for the current run
- Cache hint printed after every run showing the cache location and both management commands
- `Scanning <root> ...` message printed at start so the terminal is never silent
- Per-checker findings now printed immediately as each checker completes (instead of batched at end)

### Changed
- Default cache behavior: ruff and mypy caches now go to `/tmp/dev-quality/{ruff,mypy}` (cross-platform via `tempfile.gettempdir()`) instead of being disabled — no pollution in the target project, cache persists within the session
- Checkers table in README reorganised by stack (Shared, Python, Bash)

---

## [v0.3.0] — 2026-05-01

### Added
- `--no-cache` flag for `check-all`: disables ruff and mypy caching for a single run

### Changed
- Default cache behavior: ruff (`--cache-dir`) and mypy (`--cache-dir`) now write to `/tmp/dev-quality/` instead of the target project

---

## [v0.2.1] — 2026-05-01

### Fixed
- `check-all` no longer creates `.ruff_cache/` or `.mypy_cache/` in the target project when run from inside it — `--no-cache` passed to ruff, `--no-incremental` to mypy

---

## [v0.2.0] — 2026-05-01

### Added
- `_collect()` now uses `git ls-files --cached --others --exclude-standard` so `.gitignore` is respected; falls back to `rglob` when not in a git repo
- `ruff check` now passes `--extend-ignore S101` to suppress false positives on `assert` in pytest files
- Formatted summary table at the end of every `check-all` run showing per-checker issue counts and total result

---

## [v0.1.1] — 2026-05-01

### Added
- `check-all` command: runs all checkers, ruff, mypy, vulture, bandit, pylint C0103, and shellcheck in a single `uvx` call
- `shellcheck-py` bundled as a dependency — no system install of shellcheck required
- `.dev-quality.yaml` local config file support: `skip`, `line_length`, `max_complexity`, `max_file_lines`, `max_func_lines`, `python_version`
- `check-all` registered as a pre-commit hook in `.pre-commit-hooks.yaml`
- ruff, mypy, vulture, bandit, pylint promoted to runtime dependencies (installed automatically via uvx)

### Fixed
- `check-bash-logs` and `check-bash-tests` now exit 0 silently when `scripts/bash/` does not exist — no false positives for Python-only repos

---

## [v0.1.0] — 2026-04-30

### Added
- Initial scaffold: `stacks/`, `shared/`, `tests/`, `pyproject.toml`, `.pre-commit-hooks.yaml`
- Python stack: 6 checkers migrated from `.brain`
  - `check-abbrev` — banned abbreviations in Python (AST) and Bash (regex)
  - `check-comments` — inline and block comments in Python and Bash
  - `check-complexity` — cyclomatic complexity of Bash functions (max 6)
  - `check-size` — file and function line limits (800 / 80)
  - `check-bash-tests` — paired test file coverage for Bash scripts
  - `check-bash-logs` — `log::init_script` presence in Bash scripts
- `shared/abbrev-rules.yaml` — cross-stack denylist and allowlist
- All checkers registered as pre-commit hooks
- 100% test coverage with pytest-cov (branch coverage enabled)

### Fixed
- `check-comments`: PEP 723 `# /// script` header blocks no longer flagged as comments
- `check-abbrev`: embedded defaults so the checker works when installed in a pre-commit venv (no YAML file required at runtime)

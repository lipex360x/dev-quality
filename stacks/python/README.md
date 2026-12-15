# Python Stack

Quality pipeline for Python 3.11+ projects using `uv`.

---

## Tools

| Tool | What it validates | Config key |
|---|---|---|
| `ruff format` | Code formatting | `[tool.ruff]` |
| `ruff check` | Linting: E F I UP B SIM RET C S N PLR2004 | `[tool.ruff.lint]` |
| `mypy --strict` | Static type checking | `[tool.mypy]` |
| `bandit` | Security vulnerabilities | `[tool.bandit]` |
| `vulture` | Dead code (≥ 80% confidence) | `[tool.vulture]` |
| `pylint C0103` | Naming conventions | `[tool.pylint]` |
| `check-abbrev` | Banned abbreviations (AST-based) | `shared/abbrev-rules.yaml` |
| `check-comments` | No inline or block comments | none |
| `check-noqa` | No inline `# noqa` or `# nosec` | none |
| `check-repeated` | Same value-derivation assignment at most 2 times in a file | `max_line_repetitions` in `.dev-quality.yaml` |
| `check-size` | File ≤ 800 lines (test file ≤ 1500), function ≤ 100 lines | `max_file_lines`, `max_test_file_lines` and `max_func_lines` in `.dev-quality.yaml` |
| `check-duplicate` | Duplicate blocks in production files (pylint R0801) | `min_duplicate_lines` in `.dev-quality.yaml` |
| `semgrep` | Custom rules, only when the project has them and semgrep is installed | `.semgrep/` or `semgrep.yml` |
| `pytest + coverage` | Tests + 100% branch coverage | `[tool.coverage]` |

> [!NOTE]
> `check-all` passes its own options to the tools. `ruff check` ignores S101, S603 and S607
> in every file, and it does not read `per-file-ignores` from `pyproject.toml`
> ([#6](https://github.com/lipex360x/dev-quality/issues/6)). `bandit` does not read
> `pyproject.toml` either. `ruff` and `mypy` write their cache to the system temp directory,
> so no `.ruff_cache/` or `.mypy_cache/` is created in the target project.
> `check-all` does not run `pytest`.

---

## Custom checkers

| Script | What it does |
|---|---|
| `checkers/check_abbrev.py` | Blocks banned abbreviations via AST (Python), regex (Bash) and a lexer (TypeScript) |
| `checkers/check_comments.py` | Blocks comments. In Python it allows `# type: ignore`, `# pyright:`, `# noqa` and PEP 723 blocks |
| `checkers/check_noqa.py` | Blocks inline suppressions such as `# noqa` and `# nosec` |
| `checkers/check_repeated.py` | Finds the same value-derivation assignment repeated in a file |
| `checkers/check_size.py` | Enforces file and function line limits |
| `checkers/check_complexity.py` | Cyclomatic complexity for Bash functions |
| `checkers/check_bash_tests.py` | Every `.sh` under `scripts/bash/` must have a paired test file |
| `checkers/check_bash_logs.py` | Every `.sh` under `scripts/bash/` must call `log::init_script` |
| `checkers/check_all.py` | Orchestrates all of the above plus ruff, mypy, bandit, vulture, pylint, shellcheck, semgrep and the Node tools |

---

## Manual setup

### 1. Initialize uv project

```bash
uv init
uv python pin 3.11
```

### 2. Add dev dependencies

```bash
uv add --dev ruff mypy bandit vulture pylint pytest pytest-cov pyyaml types-pyyaml
```

### 3. Configure pyproject.toml

Key settings to match the quality pipeline:

```toml
[tool.ruff]
line-length = 120
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "SIM", "RET", "C", "S", "N", "PLR2004"]

[tool.ruff.lint.mccabe]
max-complexity = 6

[tool.mypy]
strict = true
python_version = "3.11"
explicit_package_bases = true

[tool.coverage.run]
branch = true

[tool.coverage.report]
fail_under = 100
show_missing = true
exclude_lines = [
    "if __name__ == .__main__.:",
    "pragma: no cover",
]

[tool.bandit]
skips = ["B404", "B603", "B607"]
exclude_dirs = ["tests"]

[tool.vulture]
min_confidence = 80

[tool.pylint.messages_control]
disable = "all"
enable = ["C0103"]

[tool.pylint.basic]
argument-rgx = "^([a-z_][a-z0-9_]{2,}|[ijk_]|id|pi)$"
variable-rgx  = "^([a-z_][a-z0-9_]{2,}|[ijk_]|id|pi)$"
function-rgx  = "^([a-z_][a-zA-Z0-9_]{2,}|[ijk_]|id|pi)$"
method-rgx    = "^([a-z_][a-zA-Z0-9_]{2,}|[ijk_]|id|pi)$"
```

### 4. Configure pre-commit

```bash
uv tool install pre-commit
pre-commit install
```

Add to `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: https://github.com/lipex360x/dev-quality
    rev: v0.17.6
    hooks:
      - id: check-all
```

> [!NOTE]
> If the first run fails with `Package 'dev-quality' requires a different Python`, set
> `default_language_version` in `.pre-commit-config.yaml`:
> see [the fix](../../README.md#error-requires-a-different-python).

### 5. Verify

```bash
pre-commit run --all-files
uv run pytest
```

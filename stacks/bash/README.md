# Bash Stack

Quality pipeline for Bash scripts.

---

## Tools

| Tool | What it validates |
|---|---|
| `shellcheck` | Bugs, bad practices, portability issues |
| `check-abbrev` | Banned abbreviations in variable and function names |
| `check-comments` | Inline and block comments (except shebangs and `# shellcheck` directives) |
| `check-complexity` | Cyclomatic complexity of functions (default max: 6) |
| `check-repeated` | Same value-derivation assignment repeated more than 2 times in a file |
| `check-size` | Files over 800 lines (test files: 1500) or functions over 100 lines. When `check-size` runs on its own, the function limit is 80 |
| `check-bash-tests` | Every `.sh` under `scripts/bash/`, outside `hooks/` and `tests/`, must have a paired test file |
| `check-bash-logs` | Every `.sh` under `scripts/bash/`, outside `hooks/`, `tests/`, and `lib/`, must call `log::init_script` |

> [!NOTE]
> All bash checkers are implemented as Python scripts in `stacks/python/checkers/`.
> `shellcheck` is bundled via `shellcheck-py` — no system install required.

---

## Manual setup

### 1. Add pre-commit hook

```yaml
repos:
  - repo: https://github.com/lipex360x/dev-quality
    rev: v0.17.3
    hooks:
      - id: check-all
```

`check-all` includes shellcheck and all bash checkers automatically.

> [!NOTE]
> If the first run fails with `Package 'dev-quality' requires a different Python`, set
> `default_language_version` in `.pre-commit-config.yaml`:
> see [the fix](../../README.md#error-requires-a-different-python).

### 2. Run on demand

```bash
uvx --from git+https://github.com/lipex360x/dev-quality check-all /path/to/project
```

### 3. Skip bash-specific checkers

Add to `.dev-quality.yaml` at the project root:

```yaml
skip:
  - check-bash-tests
  - check-bash-logs
  - shellcheck
```

---

## Checker details

### check-complexity

Starts at 1 for each function and adds 1 for each line that starts with `if`, `elif`, `for`, `while` or `until`, and 1 for each `;;` of a `case`. It does not count `&&` and `||`. Flags functions above the configured limit.

Default max: `6`. Override via `.dev-quality.yaml`:

```yaml
max_complexity: 8
```

### check-bash-tests

Checks that every `.sh` file under `scripts/bash/` (excluding `hooks/` and `tests/` subdirectories) has a corresponding test file at `scripts/bash/tests/<name>.test.sh`. A project without `scripts/bash/` is not checked.

### check-bash-logs

Checks that every `.sh` file under `scripts/bash/` (excluding `hooks/`, `tests/`, and `lib/` subdirectories) contains a call to `log::init_script`. A file named `statusline.sh` is exempt. A project without `scripts/bash/` is not checked.

# dev-quality — Bash rules

Applies to `.sh` files only. General rules (TDD, abbreviations, comments, size limits) are in `./SKILL.md`.

---

## Abbreviation allowlist (Bash additions)

In addition to the core allowlist (`SKILL.md`), these are always permitted in Bash:

`dest`

---

## Comment exceptions (Bash)

In addition to shebangs, these are the only allowed comments in `.sh` files:

| Allowed | Example |
|---------|---------|
| Shellcheck directives | `# shellcheck source=/dev/null` |

---

## Complexity

Maximum cyclomatic complexity per function: **6** (default; override with `max_complexity` in `.dev-quality.yaml`).

Each function starts at 1. Each line that starts with `if`, `elif`, `for`, `while` or `until` adds 1, and each `;;` of a `case` adds 1. A `case` does not score lower than an `if/elif` chain.

Reduce complexity by:
- Extracting nested conditions into named helper functions
- Keeping each function to one decision path

---

## Test pairing

Every `.sh` under `scripts/bash/`, outside `hooks/` and `tests/`, must have a paired test file in `scripts/bash/tests/`. The name of the script is enough: subfolders do not change the path of the test.

```
scripts/bash/deploy.sh        → scripts/bash/tests/deploy.test.sh
scripts/bash/server/setup.sh  → scripts/bash/tests/setup.test.sh
```

Scripts in other folders are not checked.

Create the test file before the script file (TDD).

---

## Log initialisation

Every `.sh` under `scripts/bash/`, outside `hooks/`, `tests/`, and `lib/`, must call `log::init_script` near the top of the file.

---

## Bash self-audit

In addition to the Core self-audit (`SKILL.md`):

5. Every new Bash script under `scripts/bash/` has a paired test file.
6. Every new Bash script under `scripts/bash/` calls `log::init_script`.

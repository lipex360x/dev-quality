# dev-quality

Central repository for code quality tooling. Houses custom checker scripts,
pre-commit hook definitions, and a skill for AI assistants.

This repo is the **implementation**. The [engineering-blueprint](https://github.com/lipex360x/engineering-blueprint)
is the **spec** — consult it for decisions, tool categories, and rationale.
The `.brain` project (`~/www/claude/.brain`) is the most up-to-date reference
for conventions currently in use.

---

## Purpose

Eliminate manual copying of quality tooling across projects.
Other projects reference this repo — they never own a copy of the checkers.

---

## Architecture

```
stacks/
  python/
    checkers/       ← checker scripts of all stacks (no framework deps beyond stdlib + yaml)
    README.md       ← manual setup instructions for Python stack
  bash/
    README.md
  typescript/
    README.md
    hooks/          ← script that the oxlint and oxfmt hooks run (direct binary, else vp)
shared/
  abbrev-rules.yaml ← cross-stack banned abbreviations
skill/              ← skill files that `install-skill` copies: SKILL.md (Core) and one file per language
tests/              ← one or more `*.test.py` files per checker
release.py          ← version bump, tag and GitHub Release
.pre-commit-hooks.yaml ← all hook definitions consumed by other projects
pyproject.toml      ← config for running checkers and tests in this repo itself
```

---

## How other projects consume this

**Pre-commit (reference by tag):**
```yaml
- repo: https://github.com/lipex360x/dev-quality
  rev: vX.Y.Z
  hooks:
    - id: check-all
```

**On demand (no install):**
```bash
uvx --from git+https://github.com/lipex360x/dev-quality check-all .
```

`bootstrap.py`, a script that sets up a new project with one command, is planned but
does not exist yet. Until then, follow the manual setup in `stacks/<name>/README.md`.

---

## Stacks

| Stack | Status | Checkers |
|---|---|---|
| Python | in progress | check_abbrev, check_comments, check_noqa, check_size, check_repeated, ruff, mypy, vulture, bandit, pylint, check-duplicate, semgrep |
| Bash | in progress | check_abbrev, check_comments, check_complexity, check_size, check_repeated, check_bash_tests, check_bash_logs, shellcheck |
| TypeScript | in progress | check_abbrev, check_comments, check_noqa, check_size, check_repeated, oxlint, oxfmt, knip, jscpd |

---

## Adding a new stack

1. Create `stacks/<name>/` with a `README.md` documenting manual setup
2. Add checker scripts to `stacks/python/checkers/` if needed, and list them in `pyproject.toml` (`py-modules` and `[project.scripts]`)
3. Register hooks in `.pre-commit-hooks.yaml`
4. Add the language rules in `skill/<name>.md`
5. Update the stack table above

---

## Testing as a user

When asked to test or validate behavior as a user would, always use `uvx` fetching
from the published GitHub tag — never `uv run`:

```bash
cd /path/to/target-project
uvx --from git+https://github.com/lipex360x/dev-quality check-all .
```

`uv run` uses the local source and bypasses the published package. `uvx` is what
real users run.

---

## Key rules in this repo

- **TDD**: test file first, implementation second. No exceptions.
- **No comments** in `.py` and `.sh` files. Allowed: `# type: ignore`, `# pyright:` and PEP 723 blocks in `.py`; shebangs and `# shellcheck` in `.sh`. `check-noqa` rejects `# noqa` and `# nosec`.
- **No abbreviations**: reads `shared/abbrev-rules.yaml`.
- **Coverage**: 100% — checkers are small enough to cover fully.
- Individual checkers (`check_abbrev`, `check_comments`, etc.) are **standalone**: only stdlib, `pyyaml` and the shared lexer `ts_source`.
- `check_all` orchestrates all tools and depends on ruff, mypy, bandit, vulture, pylint, shellcheck-py.

---

## Versioning

After every behavior-changing commit to this repo, bump the version and tag the release.

**Where to update:** the top entry of `CHANGELOG.md`

**Then release using the script:**
```bash
uv run release.py --dry-run  # preview first
uv run release.py --release  # bumps the version, creates tag, pushes, creates GitHub Release
```

CHANGELOG is the **source of truth** for the version. The script reads the top entry,
updates `pyproject.toml`, the README badge and every `rev:` in `README.md` automatically,
and commits those changes. Never update them manually: `release.py` handles them.
It does not touch the stack READMEs: update their `rev:` by hand, in the commit of the
CHANGELOG entry.
Never use manual `git tag` / `git push` / `gh release create` — always use the script.

**On every behavior-changing commit:**
1. `CHANGELOG.md` → add entry under the new version (this sets the version)
2. `skill/SKILL.md` (Core) and the relevant language file (`skill/python.md`, `skill/bash.md`, ...) — update the right layer:
   - **Core layer** (`skill/SKILL.md`, language-agnostic) for changes to: TDD, abbreviations, comments, size limits, `.dev-quality.yaml`, self-audit, install/update flow, commands. These rules apply to every language.
   - **Language layer** (`skill/python.md`, `skill/bash.md`, `skill/typescript.md`, ...) for changes that only apply to one language: linter rules, type-checker conventions, naming patterns, language-specific tooling.
   - **Adding a new language** → add a new file `skill/<language>.md` and link it from `SKILL.md`. Do not duplicate Core rules in it: the language file only carries what is genuinely specific.
3. `README.md` → update any user-facing sections affected by the change (new commands, new config keys, updated defaults, new workflows, new languages). README must always reflect the current behavior — never leave it out of sync.
4. Commit
5. `uv run release.py --release` → reads version from CHANGELOG, updates `pyproject.toml` + README badge, commits those, creates tag, pushes, creates GitHub Release
6. Update the installed skill from the published tag, then commit and push it in `.brain`:
   ```bash
   uvx --from git+https://github.com/lipex360x/dev-quality@vX.Y.Z install-skill
   git -C ~/www/claude/.brain add skills/dev-quality
   git -C ~/www/claude/.brain commit -m "docs(dev-quality): sync skill with dev-quality vX.Y.Z" -- skills/dev-quality
   git -C ~/www/claude/.brain push
   ```
   `install-skill` uses the path saved in `~/.config/dev-quality/skill_path` (`~/www/claude/.brain/skills`). `~/.claude/skills/dev-quality` is a symlink to that folder, so the loaded skill only changes after this step. Stage only `skills/dev-quality`, never unrelated changes in `.brain`.

**The skill is consumed by multiple AI assistants — not just Claude.** The `install-skill` command exists precisely because users install it into whatever skills directory their tool uses (Claude Code, Cursor, Continue, custom). Therefore:
- `SKILL.md` frontmatter must use only portable fields (`name`, `description`) — no `allowed-tools`, `user-invocable`, or other Claude-specific keys
- The body must be tool-neutral — no "Claude does X", no slash-command references, no tool-specific tool names. Use imperative voice or "the AI assistant" when a subject is unavoidable.
- When in doubt, ask: "would a non-Claude tool that loaded this file still understand it?" — if no, rewrite.

**For documentation-only commits** (README prose, CLAUDE.md, guides): commit + `git push`, do **not** run `release.py`.

Always push after every commit — behavior-changing or docs-only.

**Two modes:**
- `uv run release.py` — updates `pyproject.toml` + README badge + commits, no tag/release
- `uv run release.py --release` — same as above, then creates tag + GitHub Release
- `uv run release.py --dry-run` — preview only, no git operations

**Only tag when the package behavior changes** — new checker, bug fix that affects output, new config param, new command, new hook. Do NOT tag for docs, CLAUDE.md updates, status changes, or test-only commits.

**Semver rules — choose based on what was committed:**

| Change | Bump |
|---|---|
| Bug fix, behavior correction | `patch` — `v0.1.x` |
| New checker, new config param, new command, new hook | `minor` — `v0.x.0` |
| Breaking change: hook renamed/removed, config key renamed, checker output format changed | `major` — `vx.0.0` |

Always push the tag immediately after the version bump commit. Never batch multiple features under a single tag bump.

---

## Current status (2026-12-12)

- [x] Python stack checkers migrated from `.brain`
- [x] `shared/abbrev-rules.yaml` populated
- [x] `.pre-commit-hooks.yaml` defined
- [x] `pyproject.toml` configured
- [x] First release tagged (`v0.1.1`)
- [x] TypeScript stack (`v0.16.0`)
- [ ] `bootstrap.py` implemented
- [ ] `netbeans-setup` consuming this repo via pre-commit

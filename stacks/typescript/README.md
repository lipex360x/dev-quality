# TypeScript Stack

Quality pipeline for TypeScript and JavaScript projects (`.ts`, `.tsx`, `.js`, `.jsx`, `.mjs`, `.cjs`).

The Node toolchain is [Oxc](https://oxc.rs): `oxlint` for linting and type checking, `oxfmt` for formatting. One linter run covers what ESLint, typescript-eslint and `tsc --noEmit` did before.

---

## Tools

| Tool | What it validates | Runs from |
|---|---|---|
| `check-abbrev` | Banned abbreviations in variable, function, method, parameter and `catch` names | dev-quality (Python) |
| `check-comments` | `//` and `/* */` comments, except the allowed directives (see below) | dev-quality (Python) |
| `check-noqa` | Inline suppressions: `eslint-disable*`, `oxlint-disable*`, `@ts-ignore`, `@ts-nocheck`, `@ts-expect-error` without a description | dev-quality (Python) |
| `check-repeated` | The same value-derivation assignment repeated in a file | dev-quality (Python) |
| `check-size` | File and named function line limits | dev-quality (Python) |
| `oxlint` | Lint rules, type-aware rules and TypeScript compiler errors (`--type-aware --type-check`) | `node_modules/.bin/` |
| `oxfmt` | Formatting of the whole project: TS, JS, CSS, JSON, Markdown (`oxfmt --check`) | `node_modules/.bin/` |
| `knip` | Unused files, exports and dependencies | `node_modules/.bin/` |
| `jscpd` | Duplicate code in Python, Bash, TypeScript and JavaScript in one pass | `node_modules/.bin/` |

> [!NOTE]
> The custom checkers read TypeScript as text. They need Python and `uv`, not Node.
> The Node tools cannot be shipped through pip or uvx, so `check-all` calls the
> binaries installed in the target project. dev-quality never installs them.

---

## Manual setup

### 1. Install the Node tools in the project

```bash
npm install --save-dev oxlint oxlint-tsgolint oxfmt knip jscpd
```

`oxlint-tsgolint` runs the type-aware rules and the type check. It needs a
`tsconfig.json`. Without `tsconfig.json`, `check-all` runs `oxlint` without
`--type-aware --type-check`. With `tsconfig.json` and without `oxlint-tsgolint`,
`oxlint` fails with `Failed to find type-aware linter executable`.

A Vite+ project (`vite-plus`) already gets `oxlint` and `oxfmt` from `vite-plus`, but
pnpm does not link them into `node_modules/.bin/`. When `node_modules/.bin/oxlint` or
`node_modules/.bin/oxfmt` is missing and `node_modules/.bin/vp` exists, `check-all`
runs `vp lint` or `vp fmt` with the same arguments. The summary still shows `oxlint`
and `oxfmt`. The individual `oxlint` and `oxfmt` hooks follow the same rule (see step 4).

Create the configs:

```bash
npx oxlint --init
npx oxfmt --init
```

`.oxlintrc.json` holds the rules, plugins (`react`, `nextjs`, `vitest`, ...) and
per-folder `overrides`. Framework rules are owned by each project.

Coming from other tools:

| From | Command |
|---|---|
| Prettier config | `npx oxfmt --migrate=prettier` |
| Biome config (formatter) | `npx oxfmt --migrate=biome` |
| ESLint config | `npx @oxlint/migrate` |

Tested with oxlint 1.97, oxfmt 0.82, TypeScript 7.0 and jscpd 5.4.

### 2. Tell knip that the tools are used

knip only sees a dependency as used when something in the project calls it. The tools
that only `check-all` calls show up as unused devDependencies. Declare them as npm
scripts. knip then also accepts `oxlint-tsgolint`, which `oxlint --type-aware` loads:

```json
{
  "scripts": {
    "lint": "oxlint --type-aware --type-check",
    "format": "oxfmt",
    "duplicates": "jscpd ."
  }
}
```

### 3. Run on demand

```bash
uvx --from git+https://github.com/lipex360x/dev-quality check-all .
```

`check-all` detects the stack from the file extensions. When the project has TypeScript
or JavaScript files, it runs `oxlint`, `oxfmt`, `knip` and `jscpd`. `jscpd` replaces
`check-duplicate`, which is Python only. A project without TypeScript files behaves
exactly as before.

A tool that is not installed in `node_modules/.bin/` is not run (for `oxlint` and
`oxfmt`, `check-all` first tries `vp`, see step 1). The summary shows it,
so a project without installed dependencies does not look clean:

```
 oxlint             PASS
 oxfmt              PASS
 knip               SKIP   not installed
 jscpd              SKIP   not installed
```

The exit code is still 0, and pre-commit hides the output of a hook that passes. So a
commit can go through with no lint, no type check and no format check. To block it, add
this to `.dev-quality.yaml` at the project root. Every TypeScript project should set it:

```yaml
require_node_tools: true
```

A tool that is not installed is then a failure, and the exit code is 1:

```
 knip               FAIL   not installed
 jscpd              FAIL   not installed
```

The default is `false`. A tool listed in `skip` is never required. The key has no effect
in a project without TypeScript or JavaScript files.

A tool that fails shows `FAIL` with no number, and the total of the summary does not
include it. The output of the tool is printed above the summary.

`oxlint` and `oxfmt` write no cache files, so `--no-cache` changes nothing for them.

### 4. Add pre-commit hooks

```yaml
repos:
  - repo: https://github.com/lipex360x/dev-quality
    rev: v0.17.6
    hooks:
      - id: check-all
```

Set `require_node_tools: true` (see step 3), so that the hook blocks the commit when
`node_modules/` does not exist. The hook runs only when the commit has source files.

Or pick individual hooks. The Node hooks run `node_modules/.bin/<tool>`, so they use
the project's own versions and configs. The `oxlint` and `oxfmt` hooks follow the same
rule as `check-all`: they run `node_modules/.bin/oxlint` or `node_modules/.bin/oxfmt`
when it exists, else `node_modules/.bin/vp lint` or `node_modules/.bin/vp fmt --check`
with the same arguments. When neither exists, the hook fails with a message that names
both paths.
Run `npm install` before `pre-commit run`. The Node hooks need the Node project at the
repository root. When it is in a subfolder, see step 5.

```yaml
repos:
  - repo: https://github.com/lipex360x/dev-quality
    rev: v0.17.6
    hooks:
      - id: check-abbrev
      - id: check-comments
      - id: check-noqa
      - id: check-size
      - id: check-repeated
      - id: oxlint
      - id: oxfmt
      - id: knip
      - id: jscpd
```

The `oxlint` hook always runs with `--type-aware --type-check`, so it needs
`tsconfig.json` and `oxlint-tsgolint`. In a Vite+ project, `vp lint` brings its own
type-aware linter, so `oxlint-tsgolint` is not needed there. A JavaScript-only project
uses `check-all` instead.

> [!NOTE]
> If the first run fails with `Package 'dev-quality' requires a different Python`, set
> `default_language_version` in `.pre-commit-config.yaml`:
> see [the fix](../../README.md#error-requires-a-different-python).

### 5. Node project in a subfolder

Use this setup when `package.json` is not at the root of the git repository:

```
repo/
  .gitignore
  .pre-commit-config.yaml
  scripts/legacy.py
  web/
    .dev-quality.yaml
    .oxfmtrc.json
    .oxlintrc.json
    package.json
    tsconfig.json
    node_modules/
    src/
```

pre-commit runs every hook from the repository root, and `check-all` looks for
`node_modules/.bin/` and `tsconfig.json` only in the folder that it checks. Without the
folder name, it does not find the Node tools in `web/`.

1. Do steps 1 and 2 inside `web/`.
2. Create `web/.dev-quality.yaml`. `check-all` reads the file from the folder that it
   checks, so a `.dev-quality.yaml` at the repository root has no effect here:

   ```yaml
   require_node_tools: true
   ```

3. Add `node_modules/` to the `.gitignore` at the repository root or to `web/.gitignore`.
   One of them is enough. Before v0.17.2, a commit from a linked git worktree needed the
   line in `web/.gitignore`.
4. In `.pre-commit-config.yaml`, at the repository root, pass the folder to the `check-all`
   hook with `args`:

   ```yaml
   repos:
     - repo: https://github.com/lipex360x/dev-quality
       rev: v0.17.6
       hooks:
         - id: check-all
           args: [web]
   ```

5. Run `pre-commit run --all-files --verbose` from the repository root. The output starts
   with `Scanning /path/to/repo/web ...`, and the summary has a row for `oxlint`, `oxfmt`,
   `knip` and `jscpd`.

On demand, pass the same folder:

```bash
uvx --from git+https://github.com/lipex360x/dev-quality check-all web
```

Limits of this setup:

- Files outside `web/` are not checked. In the example, `scripts/legacy.py` is not checked.
  To check them, add the shared hooks that you need, such as `check-abbrev`, with
  `exclude: ^web/`.
- The individual hooks `oxlint`, `oxfmt`, `knip` and `jscpd` do not work. They run
  `node_modules/.bin/<tool>` from the repository root and fail with
  ``Executable `node_modules/.bin/knip` not found``, or for `oxlint` and `oxfmt` with
  a message that names `node_modules/.bin/<tool>` and `node_modules/.bin/vp`. Use
  `check-all` with `args`.

### 6. Skip tools

Add to `.dev-quality.yaml` at the project root:

```yaml
skip:
  - knip
  - jscpd
```

Valid TypeScript names: `oxlint`, `oxfmt`, `knip`, `jscpd`, plus the shared checkers
(`check-abbrev`, `check-comments`, `check-noqa`, `check-repeated`, `check-size`).

---

## Test coverage gate

`check-all` does not run the test suite, for TypeScript or for Python. Enforce the
coverage threshold in the test runner config and run it as a local pre-commit hook.
Example with Vitest:

```ts
import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    coverage: {
      provider: "v8",
      thresholds: { lines: 95, functions: 95, branches: 95, statements: 95 },
    },
  },
});
```

```yaml
repos:
  - repo: local
    hooks:
      - id: vitest-coverage
        name: Tests with coverage
        entry: npx vitest run --coverage
        language: system
        pass_filenames: false
        types_or: [ts, tsx, javascript, jsx]
```

---

## Checker details

### Comment exceptions

| Allowed | Example |
|---|---|
| Shebang | `#!/usr/bin/env node` |
| Triple-slash directives | `/// <reference types="next" />` |
| TypeScript directives | `// @ts-check`, `// @ts-expect-error <description>` |
| Lint directives | `// oxlint-disable-next-line`, `/* eslint-enable */` |
| One-line JSDoc type | `/** @type {import('next').NextConfig} */` |

Comment markers inside strings, template literals and regex literals are not comments.
In `.tsx` and `.jsx` files, JSX text is not code: `//` and `/*` in it, such as a URL in
`<p>https://example.com</p>`, are not comments. `{/* ... */}` inside JSX is a comment.

Suppression directives (`oxlint-disable*`, `eslint-disable*`, `@ts-ignore`,
`@ts-nocheck`) pass `check-comments` but fail `check-noqa`, so each one is reported
once, by the suppressions checker. Put legitimate exceptions in the `overrides` of
`.oxlintrc.json`.

### Inline suppressions

`@ts-expect-error` is allowed when it has a description, the same way Python allows
`# type: ignore`. It fails when the error it expects goes away, so it cannot hide a
fixed problem. `@ts-ignore` and `@ts-nocheck` are always flagged.

### Function size

`check-size` measures named functions: function declarations, class and object
methods, and arrow functions or function expressions assigned to a variable or a
property. Anonymous callbacks, such as the body of a `describe(...)` block, are not
measured. Files named `*.test.*`, `*.spec.*` or placed under `__tests__/` use
`max_test_file_lines`.

### Repeated lines

`check-repeated` applies the Python rule to TypeScript: a line is a value-derivation
assignment when it declares (`const`, `let`, `var`) or ends with `;`. JSX attributes
such as `className="..."` are not assignments and are never flagged.

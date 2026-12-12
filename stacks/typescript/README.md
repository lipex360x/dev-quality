# TypeScript Stack

Quality pipeline for TypeScript and JavaScript projects (`.ts`, `.tsx`, `.js`, `.jsx`, `.mjs`, `.cjs`).

---

## Tools

| Tool | What it validates | Runs from |
|---|---|---|
| `check-abbrev` | Banned abbreviations in variable, function, method, parameter and `catch` names | dev-quality (Python) |
| `check-comments` | `//` and `/* */` comments, except the allowed directives (see below) | dev-quality (Python) |
| `check-noqa` | Inline suppressions: `eslint-disable*`, `@ts-ignore`, `@ts-nocheck`, `@ts-expect-error` without a description | dev-quality (Python) |
| `check-repeated` | The same value-derivation assignment repeated in a file | dev-quality (Python) |
| `check-size` | File and named function line limits | dev-quality (Python) |
| `tsc` | Type checking (`tsc --noEmit -p .`) | `node_modules/.bin/` |
| `eslint` | Linting with the project's own `eslint.config` | `node_modules/.bin/` |
| `prettier` | Formatting (`prettier --check`) | `node_modules/.bin/` |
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
npm install --save-dev typescript eslint prettier knip jscpd
```

Add the ESLint presets your project needs (for example `typescript-eslint`) and create
`eslint.config.mjs`. Framework presets (React, Next.js) are owned by each project.
`jscpd` 5.x is the tested version.

### 2. Tell knip that prettier and jscpd are used

knip only sees a dependency as used when something in the project calls it. The tools
that only `check-all` calls show up as unused devDependencies. Declare them as npm scripts:

```json
{
  "scripts": {
    "format": "prettier --write .",
    "duplicates": "jscpd ."
  }
}
```

### 3. Run on demand

```bash
uvx --from git+https://github.com/lipex360x/dev-quality check-all .
```

`check-all` detects the stack from the file extensions. When the project has TypeScript
or JavaScript files, it runs `tsc`, `eslint`, `prettier`, `knip` and `jscpd`. `jscpd`
replaces `check-duplicate`, which is Python only. A project without TypeScript files
behaves exactly as before.

A tool that is not installed in `node_modules/.bin/` is not run. The summary shows it,
so a project without installed dependencies does not look clean:

```
 tsc                PASS
 eslint             PASS
 prettier           PASS
 knip               SKIP   not installed
 jscpd              SKIP   not installed
```

`tsc` also shows `SKIP   no tsconfig.json` when the project has no `tsconfig.json`.

### 4. Add pre-commit hooks

```yaml
repos:
  - repo: https://github.com/lipex360x/dev-quality
    rev: v0.16.0
    hooks:
      - id: check-all
```

Or pick individual hooks. The Node hooks use `language: system` and run
`node_modules/.bin/<tool>`, so they use the project's own versions, configs and plugins.
Run `npm install` before `pre-commit run`.

```yaml
repos:
  - repo: https://github.com/lipex360x/dev-quality
    rev: v0.16.0
    hooks:
      - id: check-abbrev
      - id: check-comments
      - id: check-noqa
      - id: check-size
      - id: check-repeated
      - id: tsc
      - id: eslint
      - id: prettier
      - id: knip
      - id: jscpd
```

### 5. Skip tools

Add to `.dev-quality.yaml` at the project root:

```yaml
skip:
  - knip
  - jscpd
```

Valid TypeScript names: `tsc`, `eslint`, `prettier`, `knip`, `jscpd`, plus the shared
checkers (`check-abbrev`, `check-comments`, `check-noqa`, `check-repeated`, `check-size`).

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
| ESLint directives | `// eslint-disable-next-line`, `/* eslint-enable */` |
| One-line JSDoc type | `/** @type {import('next').NextConfig} */` |

Suppression directives (`eslint-disable*`, `@ts-ignore`, `@ts-nocheck`) pass
`check-comments` but fail `check-noqa`, so each one is reported once, by the
suppressions checker. Put legitimate exceptions in the per-file config of
`eslint.config`.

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

# dev-quality: TypeScript rules

Applies to `.ts`, `.tsx`, `.js`, `.jsx`, `.mjs` and `.cjs` files. General rules (TDD, abbreviations, comments, size limits) are in `./SKILL.md`.

---

## Tools run by `check-all`

When the project has TypeScript or JavaScript files, `check-all` runs these tools from `node_modules/.bin/` of the project:

| Tool | What it checks |
|------|----------------|
| `oxlint --type-aware --type-check` | Lint rules from `.oxlintrc.json`, type-aware rules and TypeScript compiler errors (type flags only when `tsconfig.json` exists) |
| `oxfmt --check` | Formatting of the whole project (TS, JS, CSS, JSON, Markdown) |
| `knip` | Unused files, exports and dependencies |
| `jscpd` | Duplicate code in Python, Bash, TypeScript and JavaScript (replaces `check-duplicate`) |

In a Vite+ project, `oxlint` and `oxfmt` are not in `node_modules/.bin/`: `check-all` runs `vp lint` and `vp fmt --check` with the same arguments, and the summary still says `oxlint` and `oxfmt`.

A tool missing from `node_modules/.bin/` shows `SKIP   not installed` in the summary. Install the project dependencies before trusting a clean result.

Set `require_node_tools: true` in `.dev-quality.yaml` of every TypeScript project. A missing tool then shows `FAIL   not installed` and the exit code is 1. When this happens, install the project dependencies. Do not remove the key and do not add the tool to `skip` to make the run pass.

A tool that fails shows `FAIL` with no number, and the total of the summary does not include it. Read the output of the tool above the summary to find the problems.

---

## Abbreviations in TypeScript

`check-abbrev` reads these declarations:

- `const`, `let` and `var` names, including destructured names (`const { body: request } = response`)
- function and method names
- parameters, including arrow function parameters (`items.map((item) => ...)`)
- `catch (error)` bindings

Callback parameters are not exempt:

```ts
items.sort((first, second) => first.position - second.position);   // correct
items.sort((a, b) => a.position - b.position);                       // ABBREV
```

When a framework imposes a name, such as `params` in a Next.js page, rename it in the destructuring (`{ params: routeParameters }`) or add it to `abbrev_allowlist` in `.dev-quality.yaml`.

---

## Comment exceptions (TypeScript)

In addition to shebangs, these are the only allowed comments:

| Allowed | Example |
|---------|---------|
| Triple-slash directives | `/// <reference types="next" />` |
| TypeScript directives | `// @ts-check`, `// @ts-expect-error <description>` |
| Lint directives | `// oxlint-disable-next-line`, `/* eslint-enable */` |
| One-line JSDoc type | `/** @type {import('next').NextConfig} */` |

Comment markers inside strings, template literals and regex literals are not comments. In `.tsx` and `.jsx` files, markers inside JSX text are not comments either, so `<p>https://example.com</p>` is fine. `{/* ... */}` inside JSX is a comment.

---

## Inline suppressions

`check-noqa` rejects:

- `oxlint-disable`, `oxlint-disable-line`, `oxlint-disable-next-line`
- `eslint-disable`, `eslint-disable-line`, `eslint-disable-next-line`
- `@ts-ignore`, `@ts-nocheck`
- `@ts-expect-error` without a description

Put legitimate exceptions in the `overrides` of `.oxlintrc.json`. When a type error cannot be fixed, use `@ts-expect-error` with a description of the reason:

```ts
// @ts-expect-error vendor types miss the two-argument overload
render(element, options);
```

---

## Function size

`check-size` measures named functions: declarations, methods, and arrow functions or function expressions assigned to a variable or property. Anonymous callbacks are not measured.

Test files are `*.test.*`, `*.spec.*` and files under `__tests__/`. They use `max_test_file_lines`.

---

## Repeated lines

A TypeScript line counts as a value-derivation assignment when it declares (`const`, `let`, `var`) or ends with `;`. Primitive literals (`true`, `false`, `null`, `undefined`, numbers), function calls, template literals and container literals are skipped, as in Python.

---

## TypeScript config keys (`.dev-quality.yaml`)

| Key | Default | Effect |
|-----|---------|--------|
| `min_duplicate_lines` | `6` | Minimum lines for `jscpd` to report a clone |
| `require_node_tools` | `false` | When `true`, a Node tool that is not installed is a failure. Tools in `skip` are not required |

Skip names: `oxlint`, `oxfmt`, `knip`, `jscpd`.

---

## Test coverage

`check-all` does not run tests. Set the coverage threshold in the test runner config (for example Vitest `coverage.thresholds`) and run the tests in a local pre-commit hook.

---

## TypeScript self-audit

In addition to the Core self-audit (`SKILL.md`):

5. No `oxlint-disable`, `eslint-disable`, `@ts-ignore` or `@ts-nocheck`; every `@ts-expect-error` has a description.
6. Callback and `catch` parameters use full names.
7. `oxlint`, `oxfmt`, `knip` and `jscpd` pass, and none of them shows `SKIP`.

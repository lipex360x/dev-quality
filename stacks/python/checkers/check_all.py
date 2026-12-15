from __future__ import annotations

import importlib.metadata
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml
from install_skill import main as _install_skill_main
from ts_source import TS_SUFFIXES

_SKIP_DIRS = frozenset(["__pycache__", ".venv", ".git", "node_modules", ".next", "dist", "build", "coverage"])
_TEST_DIRS = frozenset(["tests", "test", "__tests__"])
_MIN_DUPLICATE_FILES = 2
_NOT_INSTALLED = "not installed"
_VITE_PLUS_SUBCOMMANDS = {"oxlint": "lint", "oxfmt": "fmt"}
_CRASHED = "crashed"
_TRACEBACK_HEADER = "Traceback (most recent call last):"
_GIT_LOCATION_VARIABLES = frozenset(["GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE"])

Results = dict[str, tuple[bool, int | str | None]]


def _is_test_file(path: Path) -> bool:
    name = path.name
    return (
        any(part in _TEST_DIRS for part in path.parts)
        or name.startswith("test_")
        or name.endswith("_test.py")
        or ".test." in name
        or ".spec." in name
        or name == "conftest.py"
    )


_CUSTOM_FILE_CHECKERS = [
    "check-abbrev",
    "check-comments",
    "check-noqa",
    "check-repeated",
    "check-size",
    "check-complexity",
]
_CUSTOM_DIR_CHECKERS = [
    "check-bash-logs",
    "check-bash-tests",
]


def _git_environment() -> dict[str, str]:
    return {name: value for name, value in os.environ.items() if name not in _GIT_LOCATION_VARIABLES}


def _collect(root: Path, suffixes: frozenset[str]) -> list[Path]:
    try:
        result = subprocess.run(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            cwd=str(root),
            env=_git_environment(),
            capture_output=True,
            text=True,
            check=True,
        )
        lines = [line for line in result.stdout.splitlines() if line]
        return sorted(path for line in lines if (path := root / line).suffix in suffixes and path.is_file())
    except subprocess.CalledProcessError:
        return sorted(
            path
            for path in root.rglob("*")
            if not any(part in _SKIP_DIRS for part in path.parts) and path.suffix in suffixes and path.is_file()
        )


def _user_cache_dir() -> Path:
    return Path(tempfile.gettempdir()) / "dev-quality"


def _handle_install_skill(args: list[str]) -> None:
    sys.argv = ["install-skill"] + args[1:]
    _install_skill_main()
    sys.exit(0)


def _do_clear_cache() -> None:
    cache_dir = _user_cache_dir()
    if cache_dir.exists():
        shutil.rmtree(cache_dir)
        print(f"Cache cleared: {cache_dir}")
    else:
        print(f"No cache found at: {cache_dir}")


def _semgrep_config(root: Path) -> Path | None:
    semgrep_dir = root / ".semgrep"
    if semgrep_dir.is_dir() and (any(semgrep_dir.glob("*.yml")) or any(semgrep_dir.glob("*.yaml"))):
        return semgrep_dir
    for name in ("semgrep.yml", "semgrep.yaml"):
        candidate = root / name
        if candidate.exists():
            return candidate
    return None


def _load_config(root: Path) -> dict[str, object]:
    config_file = root / ".dev-quality.yaml"
    if not config_file.exists():
        return {}
    return yaml.safe_load(config_file.read_text(encoding="utf-8")) or {}


def _run(command: list[str], extra_env: dict[str, str] | None = None, cwd: Path | None = None) -> tuple[int, str]:
    search_path = os.pathsep.join([str(Path(sys.executable).parent), os.environ.get("PATH", os.defpath)])
    run_env = {**os.environ, "PATH": search_path, **(extra_env or {})}
    result = subprocess.run(command, capture_output=True, text=True, env=run_env, cwd=cwd)
    combined = (result.stdout + result.stderr).strip()
    return result.returncode, combined


def _run_on_files(
    command: list[str],
    files: list[Path],
    findings: list[str],
    extra_env: dict[str, str] | None = None,
) -> bool:
    if not files:
        return True
    code, output = _run([*command, *[str(file_path) for file_path in files]], extra_env)
    if output:
        findings.extend(output.splitlines())
    return code == 0


def _run_on_dir(
    command: list[str],
    root: Path,
    findings: list[str],
    extra_env: dict[str, str] | None = None,
) -> bool:
    code, output = _run([*command, str(root)], extra_env)
    if output:
        findings.extend(output.splitlines())
    return code == 0


def _outcome(ok: bool, findings: list[str]) -> tuple[bool, int | str | None]:
    if any(finding.startswith(_TRACEBACK_HEADER) for finding in findings):
        return False, _CRASHED
    return ok, len(findings)


def _print_findings(findings: list[str]) -> None:
    for finding in findings:
        print(finding)


def _status(ok: bool, count: int | str | None) -> str:
    if isinstance(count, str):
        return f"{'SKIP' if ok else 'FAIL'}   {count}"
    if ok:
        return "PASS"
    if count is None:
        return "FAIL"
    noun = "issue" if count == 1 else "issues"
    return f"FAIL   {count} {noun}"


def _print_summary(results: Results) -> None:
    if not results:
        return
    label_width = max(len(k) for k in results) + 2
    separator = "─" * (label_width + 20)
    print()
    print(separator)
    for checker, (ok, count) in results.items():
        print(f" {checker:<{label_width}} {_status(ok, count)}")
    print(separator)
    all_passed = all(ok for ok, _ in results.values())
    failed_counts = [count for ok, count in results.values() if not ok and isinstance(count, int)]
    total = sum(failed_counts) if failed_counts else None
    print(f" {'Result':<{label_width}} {_status(all_passed, total)}")
    print(separator)


def _print_cache_hint(cache_dir: Path) -> None:
    try:
        version = f"v{importlib.metadata.version('dev-quality')}"
    except importlib.metadata.PackageNotFoundError:
        version = "unknown"
    print(f"Version: {version}")
    print(f"Cache: {cache_dir}")
    print("  To clear:   check-all --clear-cache")
    print("  To disable: check-all --no-cache .")


def _run_custom_file_checkers(
    all_files: list[Path],
    skip: set[str],
    checker_envs: dict[str, dict[str, str]],
    results: Results,
) -> bool:
    passed = True
    for checker in _CUSTOM_FILE_CHECKERS:
        if checker in skip:
            continue
        findings: list[str] = []
        ok = _run_on_files([checker], all_files, findings, checker_envs.get(checker))
        _print_findings(findings)
        results[checker] = _outcome(ok, findings)
        passed &= ok
    return passed


def _run_custom_dir_checkers(
    root: Path,
    skip: set[str],
    results: Results,
) -> bool:
    passed = True
    for checker in _CUSTOM_DIR_CHECKERS:
        if checker in skip:
            continue
        findings: list[str] = []
        ok = _run_on_dir([checker], root, findings)
        _print_findings(findings)
        results[checker] = _outcome(ok, findings)
        passed &= ok
    return passed


def _run_ruff(
    py_files: list[Path],
    skip: set[str],
    ruff_cache: list[str],
    line_length: str,
    results: Results,
) -> bool:
    if "ruff" in skip:
        return True
    passed = True
    findings: list[str] = []
    ok = _run_on_files(
        [
            "ruff",
            "check",
            *ruff_cache,
            "--line-length",
            line_length,
            "--select",
            "E,F,I,UP,B,SIM,RET,C,S,N,PLR2004",
            "--extend-ignore",
            "S101,S603,S607",
            "--per-file-ignores",
            "tests/*.py:PLR2004",
            "--per-file-ignores",
            "test_*.py:PLR2004",
            "--per-file-ignores",
            "*_test.py:PLR2004",
        ],
        py_files,
        findings,
    )
    _print_findings(findings)
    results["ruff check"] = _outcome(ok, findings)
    passed &= ok
    findings = []
    ok = _run_on_files(
        ["ruff", "format", "--check", *ruff_cache, "--line-length", line_length],
        py_files,
        findings,
    )
    _print_findings(findings)
    results["ruff format"] = _outcome(ok, findings)
    passed &= ok
    return passed


def _run_py_checkers(
    py_files: list[Path],
    skip: set[str],
    ruff_cache: list[str],
    mypy_cache: list[str],
    line_length: str,
    python_version: str,
    results: Results,
) -> bool:
    passed = _run_ruff(py_files, skip, ruff_cache, line_length, results)
    if "mypy" not in skip:
        findings: list[str] = []
        mypy_files = [file_path for file_path in py_files if not _is_test_file(file_path)]
        ok = _run_on_files(
            [
                "mypy",
                "--strict",
                *mypy_cache,
                "--python-version",
                python_version,
                "--ignore-missing-imports",
                "--disable-error-code=import-untyped",
            ],
            mypy_files,
            findings,
        )
        _print_findings(findings)
        results["mypy"] = _outcome(ok, findings)
        passed &= ok

    if "vulture" not in skip:
        findings = []
        ok = _run_on_files(["vulture", "--min-confidence", "80"], py_files, findings)
        _print_findings(findings)
        results["vulture"] = _outcome(ok, findings)
        passed &= ok

    if "bandit" not in skip:
        findings = []
        ok = _run_on_files(["bandit", "-s", "B101,B404,B603,B607"], py_files, findings)
        _print_findings(findings)
        results["bandit"] = _outcome(ok, findings)
        passed &= ok

    if "pylint" not in skip:
        findings = []
        ok = _run_on_files(["pylint", "--disable=all", "--enable=C0103"], py_files, findings)
        _print_findings(findings)
        results["pylint"] = _outcome(ok, findings)
        passed &= ok

    return passed


def _run_check_duplicate(
    py_files: list[Path],
    skip: set[str],
    min_duplicate_lines: str,
    results: Results,
) -> bool:
    if "check-duplicate" in skip:
        return True
    prod_files = [file_path for file_path in py_files if not _is_test_file(file_path)]
    if len(prod_files) < _MIN_DUPLICATE_FILES:
        return True
    findings: list[str] = []
    ok = _run_on_files(
        ["pylint", "--disable=all", "--enable=R0801", f"--min-similarity-lines={min_duplicate_lines}"],
        prod_files,
        findings,
    )
    _print_findings(findings)
    results["check-duplicate"] = _outcome(ok, findings)
    return ok


def _node_binary(root: Path, tool: str) -> Path | None:
    binary = root / "node_modules" / ".bin" / tool
    return binary if binary.exists() else None


def _node_command(root: Path, tool: str) -> list[str] | None:
    binary = _node_binary(root, tool)
    if binary is not None:
        return [str(binary)]
    vite_plus = _node_binary(root, "vp")
    if vite_plus is None or tool not in _VITE_PLUS_SUBCOMMANDS:
        return None
    return [str(vite_plus), _VITE_PLUS_SUBCOMMANDS[tool]]


def _run_node_tool(
    tool: str,
    arguments: list[str],
    root: Path,
    required: bool,
    results: Results,
) -> bool:
    command = _node_command(root, tool)
    if command is None:
        results[tool] = (not required, _NOT_INSTALLED)
        return not required
    code, output = _run([*command, *arguments], cwd=root)
    passed = code == 0
    if not passed:
        _print_findings(output.splitlines())
    results[tool] = (passed, None)
    return passed


def _run_ts_checkers(
    root: Path,
    ts_files: list[Path],
    skip: set[str],
    required: bool,
    results: Results,
) -> bool:
    type_flags = ["--type-aware", "--type-check"] if (root / "tsconfig.json").exists() else []
    tools = {
        "oxlint": [*type_flags, *[str(file_path) for file_path in ts_files]],
        "oxfmt": ["--check"],
        "knip": ["--no-progress"],
    }
    passed = True
    for tool, arguments in tools.items():
        if tool not in skip:
            passed &= _run_node_tool(tool, arguments, root, required, results)
    return passed


def _run_jscpd(
    root: Path,
    source_files: list[Path],
    skip: set[str],
    min_duplicate_lines: str,
    required: bool,
    results: Results,
) -> bool:
    if "jscpd" in skip:
        return True
    prod_files = [str(file_path) for file_path in source_files if not _is_test_file(file_path)]
    arguments = ["--min-lines", min_duplicate_lines, "--exit-code", "1", "--reporters", "console", *prod_files]
    return _run_node_tool("jscpd", arguments, root, required, results)


def _run_sh_checkers(
    sh_files: list[Path],
    skip: set[str],
    results: Results,
) -> bool:
    if sh_files and "shellcheck" not in skip:
        findings: list[str] = []
        ok = _run_on_files(["shellcheck"], sh_files, findings)
        _print_findings(findings)
        results["shellcheck"] = _outcome(ok, findings)
        return ok
    return True


def _run_semgrep(
    root: Path,
    skip: set[str],
    results: Results,
) -> bool:
    semgrep_conf = _semgrep_config(root)
    if semgrep_conf and "semgrep" not in skip and shutil.which("semgrep"):
        findings: list[str] = []
        ok = _run_on_dir(["semgrep", "--config", str(semgrep_conf), "--error"], root, findings)
        _print_findings(findings)
        results["semgrep"] = _outcome(ok, findings)
        return ok
    return True


def _build_size_env(config: dict[str, object]) -> dict[str, str]:
    return {
        "CHECK_SIZE_MAX_FILE": str(config.get("max_file_lines", 800)),
        "CHECK_SIZE_MAX_FUNC": str(config.get("max_func_lines", 100)),
        "CHECK_SIZE_MAX_TEST_FILE": str(config.get("max_test_file_lines", 1500)),
    }


def _build_abbrev_env(config: dict[str, object]) -> dict[str, str]:
    min_length = str(config.get("abbrev_min_length", 2))
    extra = list(config.get("abbrev_allowlist", []))  # type: ignore[call-overload]
    abbrev_env: dict[str, str] = {"CHECK_ABBREV_MIN_LENGTH": min_length}
    if extra:
        abbrev_env["CHECK_ABBREV_ALLOWLIST_EXTRA"] = ",".join(str(item) for item in extra)
    return abbrev_env


def _build_repeated_env(config: dict[str, object]) -> dict[str, str]:
    return {
        "CHECK_REPEATED_MAX_REPETITIONS": str(config.get("max_line_repetitions", 2)),
        "CHECK_REPEATED_MIN_LINE_LENGTH": str(config.get("min_line_length", 20)),
    }


def _print_footer(outdated_warning: str | None, cache_dir: Path | None) -> None:
    if outdated_warning:
        print(outdated_warning, flush=True)
    if cache_dir is not None:
        _print_cache_hint(cache_dir)


def _warn_if_precommit_outdated(root: Path) -> str | None:
    config_path = root / ".pre-commit-config.yaml"
    if not config_path.exists():
        return None
    try:
        data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
        for repo in data.get("repos", []):
            if "lipex360x/dev-quality" not in str(repo.get("repo", "")):
                continue
            pinned = str(repo.get("rev", ""))
            current = f"v{importlib.metadata.version('dev-quality')}"
            if pinned != current:
                message = (
                    f"WARNING: .pre-commit-config.yaml is pinned to {pinned} "
                    f"but this tool is at {current}. "
                    f"Run `pre-commit autoupdate` to sync."
                )
                print(message, flush=True)
                return message
    except (OSError, yaml.YAMLError, importlib.metadata.PackageNotFoundError):
        return None
    return None


def main() -> None:
    clear_cache = "--clear-cache" in sys.argv
    no_cache = "--no-cache" in sys.argv
    args = [flag for flag in sys.argv[1:] if flag not in {"--no-cache", "--clear-cache"}]

    if clear_cache:
        _do_clear_cache()
        sys.exit(0)

    if args and args[0] == "install-skill":
        _handle_install_skill(args)

    root = Path(args[0]).resolve() if args else Path.cwd()
    print(f"Scanning {root} ...", flush=True)
    outdated_warning = _warn_if_precommit_outdated(root)

    config = _load_config(root)
    skip = set(config.get("skip", []))  # type: ignore[call-overload]
    line_length = str(config.get("line_length", 120))
    max_complexity = str(config.get("max_complexity", 6))
    python_version = str(config.get("python_version", "3.11"))
    min_duplicate_lines = str(config.get("min_duplicate_lines", 6))
    require_node_tools = bool(config.get("require_node_tools", False))

    if no_cache:
        ruff_cache: list[str] = ["--no-cache"]
        mypy_cache: list[str] = ["--no-incremental"]
        cache_dir = None
    else:
        cache_dir = _user_cache_dir()
        ruff_cache = ["--cache-dir", str(cache_dir / "ruff")]
        mypy_cache = ["--cache-dir", str(cache_dir / "mypy")]

    py_files = _collect(root, frozenset([".py"]))
    sh_files = _collect(root, frozenset([".sh"]))
    ts_files = _collect(root, TS_SUFFIXES)
    all_files = sorted(py_files + sh_files + ts_files)

    results: Results = {}
    size_env = _build_size_env(config)
    complexity_env = {"CHECK_COMPLEXITY_MAX": max_complexity}
    abbrev_env = _build_abbrev_env(config)
    repeated_env = _build_repeated_env(config)
    checker_envs: dict[str, dict[str, str]] = {
        "check-size": size_env,
        "check-complexity": complexity_env,
        "check-abbrev": abbrev_env,
        "check-repeated": repeated_env,
    }

    passed = _run_custom_file_checkers(all_files, skip, checker_envs, results)
    passed &= _run_custom_dir_checkers(root, skip, results)
    if py_files:
        passed &= _run_py_checkers(py_files, skip, ruff_cache, mypy_cache, line_length, python_version, results)
    if ts_files:
        passed &= _run_ts_checkers(root, ts_files, skip, require_node_tools, results)
        passed &= _run_jscpd(root, all_files, skip, min_duplicate_lines, require_node_tools, results)
    else:
        passed &= _run_check_duplicate(py_files, skip, min_duplicate_lines, results)
    passed &= _run_sh_checkers(sh_files, skip, results)
    passed &= _run_semgrep(root, skip, results)

    _print_summary(results)
    _print_footer(outdated_warning, cache_dir)
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()

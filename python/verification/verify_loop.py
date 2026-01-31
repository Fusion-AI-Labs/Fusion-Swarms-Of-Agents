"""
Verify Loop - Automated verification pipeline for code changes.

Runs a configurable sequence of checks (lint, type, format, security, test)
with optional auto-fix cycles. Integrates with the subagent system for
intelligent fix suggestions.

Optimized with:
- Parallel check execution via asyncio.gather
- Fix validation (re-check after fix to confirm it worked)
- Retry with backoff for transient failures
- Standalone format_code() function
"""

import asyncio
import json
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from python.helpers.circuit_breaker import retry_with_backoff

logger = logging.getLogger("FusionVerify")


@dataclass
class CheckResult:
    """Result from a single check."""
    check: str
    passed: bool
    exit_code: int = 0
    stdout: str = ""
    stderr: str = ""
    issues: List[Dict[str, Any]] = field(default_factory=list)
    fixed: int = 0


@dataclass
class VerifyResult:
    """Result from a full verification loop."""
    passed: bool
    checks: List[CheckResult] = field(default_factory=list)
    total_issues: int = 0
    total_fixed: int = 0
    cycles: int = 0

    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "total_issues": self.total_issues,
            "total_fixed": self.total_fixed,
            "cycles": self.cycles,
            "checks": [
                {"check": c.check, "passed": c.passed, "issues": len(c.issues), "fixed": c.fixed}
                for c in self.checks
            ],
        }


class VerifyLoop:
    """
    Configurable verification pipeline.

    Runs checks in parallel with optional auto-fix retry cycles.
    Validates that fixes actually worked before marking as fixed.
    """

    # Default check commands by language
    CHECKS = {
        "python": {
            "lint": {"cmd": "ruff check {path} --output-format=json", "fix_cmd": "ruff check {path} --fix"},
            "format": {"cmd": "ruff format --check {path}", "fix_cmd": "ruff format {path}"},
            "typecheck": {"cmd": "mypy {path} --ignore-missing-imports"},
            "security": {"cmd": "bandit -r {path} -f json"},
            "test": {"cmd": "python -m pytest {path} -q --tb=short"},
        },
        "rust": {
            "lint": {"cmd": "cargo clippy --manifest-path {path}/Cargo.toml -- -D warnings"},
            "format": {"cmd": "cargo fmt --manifest-path {path}/Cargo.toml -- --check", "fix_cmd": "cargo fmt --manifest-path {path}/Cargo.toml"},
            "typecheck": {"cmd": "cargo check --manifest-path {path}/Cargo.toml"},
            "test": {"cmd": "cargo test --manifest-path {path}/Cargo.toml"},
        },
        "javascript": {
            "lint": {"cmd": "yarn eslint {path} --format=json", "fix_cmd": "yarn eslint {path} --fix"},
            "format": {"cmd": "yarn prettier --check {path}", "fix_cmd": "yarn prettier --write {path}"},
            "test": {"cmd": "yarn test --passWithNoTests"},
        },
    }

    def __init__(self, language: str = "python", path: str = ".", max_fix_cycles: int = 3):
        self.language = language
        self.path = path
        self.max_fix_cycles = max_fix_cycles
        self.checks_config = self.CHECKS.get(language, self.CHECKS["python"])

    async def run(
        self,
        checks: Optional[List[str]] = None,
        auto_fix: bool = True,
    ) -> VerifyResult:
        """
        Run the verification loop.

        Checks run in parallel. If any fail and auto_fix is enabled,
        fixes are applied and the failed checks are re-run to validate.
        """
        if checks is None:
            checks = list(self.checks_config.keys())

        result = VerifyResult(passed=True)

        for cycle in range(self.max_fix_cycles + 1):
            result.cycles = cycle + 1
            result.checks = []

            # Run all checks in parallel
            check_tasks = []
            check_names = []
            for check_name in checks:
                check_cfg = self.checks_config.get(check_name)
                if not check_cfg:
                    continue
                check_names.append(check_name)
                check_tasks.append(self._run_check_with_retry(check_name, check_cfg))

            check_results = await asyncio.gather(*check_tasks, return_exceptions=True)

            # Process results
            all_passed = True
            failed_checks = []

            for i, cr in enumerate(check_results):
                if isinstance(cr, Exception):
                    cr = CheckResult(check=check_names[i], passed=False, stderr=str(cr))

                result.checks.append(cr)
                result.total_issues += len(cr.issues)

                if not cr.passed:
                    all_passed = False
                    failed_checks.append(check_names[i])

            if all_passed:
                break

            # Try auto-fix for failed checks (not on last cycle)
            if auto_fix and cycle < self.max_fix_cycles:
                fix_tasks = []
                fix_names = []
                for name in failed_checks:
                    cfg = self.checks_config.get(name, {})
                    if cfg.get("fix_cmd"):
                        fix_tasks.append(self._run_fix(name, cfg))
                        fix_names.append(name)

                if fix_tasks:
                    fix_results = await asyncio.gather(*fix_tasks, return_exceptions=True)

                    # Validate fixes by re-running the checks that were fixed
                    validate_tasks = []
                    for j, fr in enumerate(fix_results):
                        if isinstance(fr, int) and fr > 0:
                            cfg = self.checks_config[fix_names[j]]
                            validate_tasks.append(self._run_check_with_retry(fix_names[j], cfg))

                    if validate_tasks:
                        validations = await asyncio.gather(*validate_tasks, return_exceptions=True)
                        for v in validations:
                            if isinstance(v, CheckResult) and v.passed:
                                result.total_fixed += 1
                                # Update the check result
                                for cr in result.checks:
                                    if cr.check == v.check:
                                        cr.fixed = 1
                                        break

                    # Only re-check the checks that are still failing
                    checks = [
                        name for name, cr in zip(check_names, check_results)
                        if isinstance(cr, CheckResult) and not cr.passed
                    ]
                else:
                    break  # No fixable checks, stop cycling

        result.passed = all(c.passed for c in result.checks)
        return result

    async def _run_check_with_retry(self, name: str, config: dict) -> CheckResult:
        """Run a check with retry on transient failures."""
        try:
            return await retry_with_backoff(
                self._run_check,
                name, config,
                max_retries=1,
                base_delay_s=1.0,
                retryable_exceptions=(ConnectionError, OSError),
            )
        except Exception as e:
            return CheckResult(check=name, passed=False, stderr=str(e))

    async def _run_check(self, name: str, config: dict) -> CheckResult:
        """Run a single check."""
        cmd = config["cmd"].format(path=self.path)
        try:
            from python.helpers.rust_bridge import get_bridge
            bridge = get_bridge()
            if not bridge.is_connected:
                await bridge.connect()
            raw = await bridge.bash(command=cmd, timeout_ms=60000)
            data = raw.get("payload", {}).get("data", {})
            stdout = data.get("stdout", "")
            stderr = data.get("stderr", "")
            exit_code = data.get("exit_code", -1)

            passed = exit_code == 0
            issues = self._parse_issues(name, stdout, stderr)

            return CheckResult(
                check=name,
                passed=passed,
                exit_code=exit_code,
                stdout=stdout[:2000],
                stderr=stderr[:2000],
                issues=issues,
            )
        except Exception as e:
            logger.error(f"Check {name} failed: {e}")
            raise

    async def _run_fix(self, name: str, config: dict) -> int:
        """Run auto-fix command. Returns number of fixes applied."""
        fix_cmd = config.get("fix_cmd", "").format(path=self.path)
        if not fix_cmd:
            return 0
        try:
            from python.helpers.rust_bridge import get_bridge
            bridge = get_bridge()
            raw = await bridge.bash(command=fix_cmd, timeout_ms=60000)
            exit_code = raw.get("payload", {}).get("data", {}).get("exit_code", -1)
            return 1 if exit_code == 0 else 0
        except Exception:
            return 0

    def _parse_issues(self, name: str, stdout: str, stderr: str) -> list:
        """Parse check output into issue list."""
        issues = []
        output = stdout or stderr

        # Try JSON parsing first
        try:
            data = json.loads(output)
            if isinstance(data, list):
                for item in data[:20]:
                    issues.append({
                        "check": name,
                        "message": str(item.get("message", item)),
                        "location": str(item.get("filename", "")),
                    })
                return issues
            if isinstance(data, dict) and "results" in data:
                for item in data["results"][:20]:
                    issues.append({
                        "check": name,
                        "message": str(item.get("issue_text", item.get("message", ""))),
                        "location": str(item.get("filename", "")),
                    })
                return issues
        except (json.JSONDecodeError, TypeError):
            pass

        # Line-based parsing
        for line in output.strip().split("\n")[:20]:
            line = line.strip()
            if line and any(kw in line.lower() for kw in ["error", "warning", "fail"]):
                issues.append({"check": name, "message": line[:200]})

        return issues


async def format_code(
    path: str = ".",
    language: str = "python",
) -> Dict[str, Any]:
    """
    Standalone code formatting function.

    Runs the appropriate formatter (ruff format, cargo fmt, prettier)
    for the given language and path.

    Returns dict with success status and details.
    """
    formatters = {
        "python": "ruff format {path}",
        "rust": "cargo fmt --manifest-path {path}/Cargo.toml",
        "javascript": "yarn prettier --write {path}",
    }
    fmt_cmd = formatters.get(language)
    if not fmt_cmd:
        return {"success": False, "error": f"No formatter for language: {language}"}

    cmd = fmt_cmd.format(path=path)
    try:
        from python.helpers.rust_bridge import get_bridge
        bridge = get_bridge()
        if not bridge.is_connected:
            await bridge.connect()
        raw = await bridge.bash(command=cmd, timeout_ms=60000)
        data = raw.get("payload", {}).get("data", {})
        exit_code = data.get("exit_code", -1)
        return {
            "success": exit_code == 0,
            "command": cmd,
            "exit_code": exit_code,
            "stdout": data.get("stdout", "")[:1000],
            "stderr": data.get("stderr", "")[:1000],
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


async def verify(
    path: str = ".",
    language: str = "python",
    checks: Optional[List[str]] = None,
    auto_fix: bool = True,
    max_cycles: int = 3,
) -> VerifyResult:
    """Convenience function to run verification."""
    loop = VerifyLoop(language=language, path=path, max_fix_cycles=max_cycles)
    return await loop.run(checks=checks, auto_fix=auto_fix)

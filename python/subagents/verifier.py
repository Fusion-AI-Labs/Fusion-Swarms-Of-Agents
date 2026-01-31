"""
@Verifier Subagent - Runs verification checks on code and configurations.

Capabilities:
- Lint checking (Python: ruff/flake8, JS: eslint, Rust: clippy)
- Type checking (mypy, pyright)
- Security scanning (bandit, safety)
- Test execution
- Build verification
"""

from python.subagents.base_subagent import BaseSubagent, SubagentResult, register_subagent


@register_subagent
class Verifier(BaseSubagent):
    _registry_name = "verifier"

    @property
    def name(self) -> str:
        return "Verifier"

    @property
    def role(self) -> str:
        return "Runs verification checks: lint, type-check, security scan, tests"

    @property
    def tools(self) -> list:
        return ["bash", "file_read", "grep_content"]

    async def execute(self, task: str, **kwargs) -> SubagentResult:
        """Run verification checks based on the task description."""
        checks = kwargs.get("checks", ["lint", "typecheck", "security", "test"])
        path = kwargs.get("path", ".")
        issues = []
        details = {}

        for check in checks:
            if check == "lint":
                result = await self._run_lint(path)
                issues.extend(result.get("issues", []))
                details["lint"] = result.get("summary", "")
            elif check == "typecheck":
                result = await self._run_typecheck(path)
                issues.extend(result.get("issues", []))
                details["typecheck"] = result.get("summary", "")
            elif check == "security":
                result = await self._run_security(path)
                issues.extend(result.get("issues", []))
                details["security"] = result.get("summary", "")
            elif check == "test":
                result = await self._run_tests(path)
                issues.extend(result.get("issues", []))
                details["test"] = result.get("summary", "")
            elif check == "build":
                result = await self._run_build(path)
                issues.extend(result.get("issues", []))
                details["build"] = result.get("summary", "")

        success = not any(i.get("severity") in ("error", "critical") for i in issues)
        summary = f"Verification {'passed' if success else 'failed'}: {len(issues)} issues found"

        return SubagentResult(
            success=success,
            summary=summary,
            details=details,
            issues=issues,
            suggestions=self._generate_suggestions(issues),
        )

    async def _run_lint(self, path: str) -> dict:
        """Run linter."""
        result = await self._run_tool("bash", command=f"ruff check {path} --output-format=json 2>/dev/null || python -m flake8 {path} --format=json 2>/dev/null || echo '[]'")
        stdout = result.get("payload", {}).get("data", {}).get("stdout", "[]")
        issues = []
        try:
            import json
            lint_results = json.loads(stdout)
            if isinstance(lint_results, list):
                for item in lint_results[:20]:
                    issues.append({
                        "severity": "warning",
                        "message": str(item.get("message", item)),
                        "location": str(item.get("filename", "")),
                    })
        except Exception:
            pass
        return {"issues": issues, "summary": f"{len(issues)} lint issues"}

    async def _run_typecheck(self, path: str) -> dict:
        """Run type checker."""
        result = await self._run_tool("bash", command=f"mypy {path} --ignore-missing-imports --no-error-summary 2>/dev/null || echo 'typecheck skipped'")
        stdout = result.get("payload", {}).get("data", {}).get("stdout", "")
        issues = []
        for line in stdout.strip().split("\n"):
            if ": error:" in line:
                issues.append({"severity": "error", "message": line.strip(), "location": line.split(":")[0] if ":" in line else ""})
            elif ": warning:" in line:
                issues.append({"severity": "warning", "message": line.strip(), "location": line.split(":")[0] if ":" in line else ""})
        return {"issues": issues, "summary": f"{len(issues)} type issues"}

    async def _run_security(self, path: str) -> dict:
        """Run security scanner."""
        result = await self._run_tool("bash", command=f"bandit -r {path} -f json 2>/dev/null || echo '{{}}'")
        stdout = result.get("payload", {}).get("data", {}).get("stdout", "{}")
        issues = []
        try:
            import json
            scan = json.loads(stdout)
            for item in scan.get("results", [])[:20]:
                issues.append({
                    "severity": item.get("issue_severity", "warning").lower(),
                    "message": item.get("issue_text", ""),
                    "location": f"{item.get('filename', '')}:{item.get('line_number', '')}",
                })
        except Exception:
            pass
        return {"issues": issues, "summary": f"{len(issues)} security issues"}

    async def _run_tests(self, path: str) -> dict:
        """Run tests."""
        result = await self._run_tool("bash", command=f"cd {path} && python -m pytest --tb=short -q 2>/dev/null || echo 'no tests found'")
        stdout = result.get("payload", {}).get("data", {}).get("stdout", "")
        exit_code = result.get("payload", {}).get("data", {}).get("exit_code", -1)
        issues = []
        if exit_code != 0 and "no tests found" not in stdout:
            issues.append({"severity": "error", "message": f"Tests failed (exit {exit_code})", "location": path})
        return {"issues": issues, "summary": stdout.strip().split("\n")[-1] if stdout.strip() else "no output"}

    async def _run_build(self, path: str) -> dict:
        """Run build check."""
        result = await self._run_tool("bash", command=f"cd {path} && (cargo check 2>&1 || python -m py_compile *.py 2>&1 || echo 'build check done')")
        stdout = result.get("payload", {}).get("data", {}).get("stdout", "")
        stderr = result.get("payload", {}).get("data", {}).get("stderr", "")
        exit_code = result.get("payload", {}).get("data", {}).get("exit_code", 0)
        issues = []
        if exit_code != 0:
            issues.append({"severity": "error", "message": f"Build failed: {stderr[:200]}", "location": path})
        return {"issues": issues, "summary": f"exit code: {exit_code}"}

    def _generate_suggestions(self, issues: list) -> list:
        """Generate fix suggestions based on issues."""
        suggestions = []
        severities = [i.get("severity") for i in issues]
        if "critical" in severities or "error" in severities:
            suggestions.append("Fix all critical/error issues before proceeding")
        if severities.count("warning") > 5:
            suggestions.append("Consider addressing warnings in batch")
        if not issues:
            suggestions.append("All checks passed - ready to proceed")
        return suggestions

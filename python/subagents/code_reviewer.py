"""
@Code-reviewer Subagent - Reviews code changes and provides feedback.

Capabilities:
- Diff analysis
- Code quality assessment
- Security review
- Performance review
- Best practices check
"""

from python.subagents.base_subagent import BaseSubagent, SubagentResult, register_subagent


@register_subagent
class CodeReviewer(BaseSubagent):
    _registry_name = "code_reviewer"

    @property
    def name(self) -> str:
        return "Code-reviewer"

    @property
    def role(self) -> str:
        return "Reviews code changes for quality, security, and best practices"

    @property
    def tools(self) -> list:
        return ["bash", "file_read", "grep_content"]

    async def execute(self, task: str, **kwargs) -> SubagentResult:
        """Review code changes."""
        path = kwargs.get("path", ".")
        mode = kwargs.get("mode", "diff")

        if mode == "diff":
            return await self._review_diff(path, kwargs.get("staged", False))
        elif mode == "file":
            return await self._review_file(kwargs.get("file_path", ""))
        elif mode == "commit":
            return await self._review_commit(kwargs.get("commit", "HEAD"))
        else:
            return SubagentResult(success=False, summary=f"Unknown mode: {mode}")

    async def _review_diff(self, path: str, staged: bool) -> SubagentResult:
        """Review current diff."""
        cmd = "git diff --staged" if staged else "git diff"
        result = await self._run_tool("bash", command=f"cd {path} && {cmd}")
        diff = result.get("payload", {}).get("data", {}).get("stdout", "")

        if not diff.strip():
            return SubagentResult(success=True, summary="No changes to review")

        issues = []
        suggestions = []

        # Static analysis of diff
        lines = diff.split("\n")
        added_lines = [l for l in lines if l.startswith("+") and not l.startswith("+++")]
        removed_lines = [l for l in lines if l.startswith("-") and not l.startswith("---")]

        # Check for common issues in added lines
        for i, line in enumerate(added_lines):
            content = line[1:]  # Remove + prefix

            # Security checks
            if any(kw in content.lower() for kw in ["password", "secret", "api_key", "token"]):
                if "=" in content and not any(safe in content.lower() for safe in ["get(", "environ", "config", "param", "arg"]):
                    issues.append({
                        "severity": "critical",
                        "message": "Possible hardcoded credential",
                        "location": f"Added line {i+1}: {content[:80]}",
                    })

            # Debug/TODO checks
            if any(kw in content for kw in ["TODO", "FIXME", "HACK", "XXX"]):
                issues.append({
                    "severity": "info",
                    "message": f"TODO/FIXME marker found",
                    "location": f"Added line {i+1}: {content[:80]}",
                })

            # Print statement checks
            if "print(" in content and ".py" in diff:
                issues.append({
                    "severity": "warning",
                    "message": "print() statement (use logging instead?)",
                    "location": f"Added line {i+1}: {content[:80]}",
                })

        details = {
            "lines_added": len(added_lines),
            "lines_removed": len(removed_lines),
            "files_changed": sum(1 for l in lines if l.startswith("diff --git")),
        }

        if not issues:
            suggestions.append("No issues detected in the diff")
        if len(added_lines) > 200:
            suggestions.append("Large change set - consider breaking into smaller commits")

        return SubagentResult(
            success=not any(i["severity"] == "critical" for i in issues),
            summary=f"Code review: {len(issues)} issues in {details['files_changed']} files (+{details['lines_added']}/-{details['lines_removed']})",
            details=details,
            issues=issues,
            suggestions=suggestions,
        )

    async def _review_file(self, file_path: str) -> SubagentResult:
        """Review a specific file."""
        if not file_path:
            return SubagentResult(success=False, summary="No file path provided")

        result = await self._run_tool("file_read", file_path=file_path)
        content = result.get("payload", {}).get("data", {}).get("content", "")

        issues = []
        lines = content.split("\n")

        # Basic file review
        if len(lines) > 500:
            issues.append({
                "severity": "warning",
                "message": f"Large file ({len(lines)} lines) - consider splitting",
                "location": file_path,
            })

        # Check for long lines
        long_lines = [i+1 for i, l in enumerate(lines) if len(l) > 120]
        if long_lines:
            issues.append({
                "severity": "info",
                "message": f"{len(long_lines)} lines exceed 120 chars",
                "location": f"Lines: {long_lines[:5]}",
            })

        return SubagentResult(
            success=True,
            summary=f"File review: {file_path} ({len(lines)} lines, {len(issues)} issues)",
            details={"file": file_path, "lines": len(lines)},
            issues=issues,
        )

    async def _review_commit(self, commit: str) -> SubagentResult:
        """Review a specific commit."""
        result = await self._run_tool("bash", command=f"git show {commit} --stat")
        stdout = result.get("payload", {}).get("data", {}).get("stdout", "")

        diff_result = await self._run_tool("bash", command=f"git diff {commit}~1..{commit}")
        diff = diff_result.get("payload", {}).get("data", {}).get("stdout", "")

        details = {"commit": commit, "stat": stdout[:500]}

        return SubagentResult(
            success=True,
            summary=f"Commit review: {commit}",
            details=details,
        )

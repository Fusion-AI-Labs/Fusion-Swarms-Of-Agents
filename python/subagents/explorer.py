"""
@Explorer Subagent - Explores and maps codebases.

Capabilities:
- Directory structure mapping
- Dependency analysis
- Architecture documentation
- Pattern detection
- File search and content analysis
"""

from python.subagents.base_subagent import BaseSubagent, SubagentResult, register_subagent
import json


@register_subagent
class Explorer(BaseSubagent):
    _registry_name = "explorer"

    @property
    def name(self) -> str:
        return "Explorer"

    @property
    def role(self) -> str:
        return "Explores and maps codebases, analyzes structure and dependencies"

    @property
    def tools(self) -> list:
        return ["list_dir", "file_read", "glob", "grep_content", "grep_files"]

    async def execute(self, task: str, **kwargs) -> SubagentResult:
        """Explore a codebase based on the task."""
        path = kwargs.get("path", ".")
        mode = kwargs.get("mode", "overview")

        if mode == "overview":
            return await self._overview(path)
        elif mode == "search":
            pattern = kwargs.get("pattern", "")
            return await self._search(path, pattern)
        elif mode == "dependencies":
            return await self._dependencies(path)
        elif mode == "architecture":
            return await self._architecture(path)
        else:
            return SubagentResult(success=False, summary=f"Unknown mode: {mode}")

    async def _overview(self, path: str) -> SubagentResult:
        """Generate a codebase overview."""
        dir_result = await self._run_tool("list_dir", path=path, max_depth=2)
        entries = dir_result.get("payload", {}).get("data", {}).get("entries", [])

        dirs = [e["path"] for e in entries if e.get("is_dir") and e["path"]]
        files = [e["path"] for e in entries if e.get("is_file")]

        # Categorize files by extension
        ext_counts = {}
        for f in files:
            ext = f.rsplit(".", 1)[-1] if "." in f else "no_ext"
            ext_counts[ext] = ext_counts.get(ext, 0) + 1

        return SubagentResult(
            success=True,
            summary=f"Codebase overview: {len(dirs)} directories, {len(files)} files",
            details={
                "total_dirs": len(dirs),
                "total_files": len(files),
                "file_types": ext_counts,
                "top_dirs": dirs[:20],
            },
        )

    async def _search(self, path: str, pattern: str) -> SubagentResult:
        """Search for files and content matching a pattern."""
        file_result = await self._run_tool("grep_files", pattern=pattern, path=path)
        content_result = await self._run_tool("grep_content", pattern=pattern, path=path)

        matched_files = file_result.get("payload", {}).get("data", {}).get("matches", [])
        content_matches = content_result.get("payload", {}).get("data", {}).get("results", [])

        return SubagentResult(
            success=True,
            summary=f"Search '{pattern}': {len(matched_files)} files, {len(content_matches)} matches",
            details={
                "files": matched_files[:20],
                "matches": content_matches[:30],
            },
        )

    async def _dependencies(self, path: str) -> SubagentResult:
        """Analyze project dependencies."""
        deps = {}

        # Python deps
        py_result = await self._run_tool("bash", command=f"cat {path}/requirements.txt 2>/dev/null || echo ''")
        py_stdout = py_result.get("payload", {}).get("data", {}).get("stdout", "")
        if py_stdout.strip():
            deps["python"] = [l.strip() for l in py_stdout.strip().split("\n") if l.strip() and not l.startswith("#")]

        # Rust deps
        cargo_result = await self._run_tool("bash", command=f"grep -A1 '\\[dependencies\\]' {path}/Cargo.toml 2>/dev/null || echo ''")
        cargo_stdout = cargo_result.get("payload", {}).get("data", {}).get("stdout", "")
        if cargo_stdout.strip() and "dependencies" in cargo_stdout:
            deps["rust"] = cargo_stdout.strip()

        # Node deps
        pkg_result = await self._run_tool("bash", command=f"cat {path}/package.json 2>/dev/null | python3 -c 'import sys,json; d=json.load(sys.stdin); print(json.dumps(list(d.get(\"dependencies\",{{}}).keys())))' 2>/dev/null || echo '[]'")
        pkg_stdout = pkg_result.get("payload", {}).get("data", {}).get("stdout", "[]")
        try:
            node_deps = json.loads(pkg_stdout)
            if node_deps:
                deps["node"] = node_deps
        except Exception:
            pass

        return SubagentResult(
            success=True,
            summary=f"Dependencies found for {len(deps)} package managers",
            details=deps,
        )

    async def _architecture(self, path: str) -> SubagentResult:
        """Analyze project architecture patterns."""
        patterns = []

        # Check for common patterns
        checks = [
            ("MVC", "controllers|views|models"),
            ("API handlers", "api/.*\\.py"),
            ("Tests", "test_.*\\.py|.*_test\\.py"),
            ("Docker", "Dockerfile|docker-compose"),
            ("CI/CD", "\\.github/workflows|\\.gitlab-ci"),
            ("Rust core", "Cargo\\.toml"),
        ]

        for name, pattern in checks:
            result = await self._run_tool("bash", command=f"find {path} -maxdepth 3 -regex '.*({pattern}).*' 2>/dev/null | head -5")
            stdout = result.get("payload", {}).get("data", {}).get("stdout", "")
            if stdout.strip():
                patterns.append({"pattern": name, "files": stdout.strip().split("\n")})

        return SubagentResult(
            success=True,
            summary=f"Architecture analysis: {len(patterns)} patterns detected",
            details={"patterns": patterns},
        )

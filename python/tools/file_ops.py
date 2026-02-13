"""
File Operations Tool - Agent tool for file read/write/edit/search.

Uses Rust WebSocket bridge when available, falls back to pure Python.
"""

from python.helpers.tool import Tool, Response
from python.helpers.audit import audit_log
import json
import os
import re
import subprocess
import glob as globlib
import fnmatch


class FileOps(Tool):

    def _resolve_path(self, key: str = "file_path") -> None:
        """Resolve relative paths against the project root so agents find files correctly."""
        val = self.args.get(key, "")
        if val and not os.path.isabs(val) and val != ".":
            project_root = os.path.realpath(os.path.join(os.path.dirname(__file__), "..", ".."))
            resolved = os.path.join(project_root, val)
            if os.path.exists(resolved):
                self.args[key] = resolved

    async def execute(self, **kwargs) -> Response:
        method = self.args.get("method", self.method or "read")

        # Resolve relative paths against project root
        for key in ("file_path", "path", "cwd"):
            self._resolve_path(key)

        # Sandbox enforcement: block access outside project directory
        sandbox_result = self._check_sandbox(method)
        if sandbox_result and sandbox_result["blocked"]:
            return Response(message=f"[SYSTEM: {sandbox_result['reason']}]", break_loop=False)

        # Try Rust bridge first, fall back to Python
        try:
            from python.helpers.rust_bridge import get_bridge
            bridge = get_bridge()
            if not bridge.is_connected:
                await bridge.connect()
            if bridge.is_connected:
                return await self._execute_rust(bridge, method)
        except Exception:
            pass

        # Python fallback — always available
        return await self._execute_python(method)

    def _check_sandbox(self, method: str) -> dict | None:
        """Check if file operation targets are inside the project sandbox."""
        try:
            from python.helpers.file_guard import check_sandbox
            # Extract the path being accessed
            target = self.args.get("file_path") or self.args.get("path") or self.args.get("cwd") or ""
            if not target or target == ".":
                return None  # relative paths are fine
            # Only check absolute paths — relative are within project by default
            if os.path.isabs(target):
                return check_sandbox(target)
            return None
        except Exception:
            return None

    async def _execute_rust(self, bridge, method):
        """Execute via Rust WebSocket bridge (fast path)."""
        if method == "read":
            result = await bridge.file_read(
                file_path=self.args.get("file_path", ""),
                start_line=self.args.get("start_line"),
                end_line=self.args.get("end_line"),
            )
        elif method == "write":
            result = await bridge.file_write(
                file_path=self.args.get("file_path", ""),
                content=self.args.get("content", ""),
            )
        elif method == "edit":
            result = await bridge.file_edit(
                file_path=self.args.get("file_path", ""),
                old_string=self.args.get("old_string", ""),
                new_string=self.args.get("new_string", ""),
                replace_all=self.args.get("replace_all", False),
            )
        elif method == "list":
            result = await bridge.list_dir(
                path=self.args.get("path", "."),
                max_depth=self.args.get("max_depth", 3),
            )
        elif method == "glob":
            result = await bridge.glob(
                pattern=self.args.get("pattern", ""),
                path=self.args.get("path"),
            )
        elif method == "grep":
            result = await bridge.grep_content(
                pattern=self.args.get("pattern", ""),
                path=self.args.get("path"),
            )
        elif method == "grep_files":
            result = await bridge.grep_files(
                pattern=self.args.get("pattern", ""),
                path=self.args.get("path"),
            )
        elif method == "bash":
            result = await bridge.bash(
                command=self.args.get("command", ""),
                cwd=self.args.get("cwd"),
                timeout_ms=self.args.get("timeout_ms", 30000),
            )
        else:
            return Response(message=f"Unknown method: {method}", break_loop=False)

        payload = result.get("payload", {})
        data = payload.get("data", {})
        if payload.get("success", False):
            return Response(
                message=json.dumps(data, indent=2) if isinstance(data, dict) else str(data),
                break_loop=False,
            )
        else:
            return Response(message=f"Error: {payload.get('error', 'Unknown')}", break_loop=False)

    async def _execute_python(self, method):
        """Pure Python fallback — no Rust bridge needed."""
        try:
            if method == "read":
                return self._py_read()
            elif method == "write":
                return self._py_write()
            elif method == "edit":
                return self._py_edit()
            elif method == "list":
                return self._py_list()
            elif method == "glob":
                return self._py_glob()
            elif method == "grep":
                return self._py_grep()
            elif method == "grep_files":
                return self._py_grep_files()
            elif method == "bash":
                return self._py_bash()
            else:
                return Response(message=f"Unknown method: {method}", break_loop=False)
        except Exception as e:
            return Response(message=f"file_ops.{method} failed: {e}", break_loop=False)

    def _py_read(self) -> Response:
        fp = self.args.get("file_path", "")
        if not fp or not os.path.isfile(fp):
            return Response(message=f"File not found: {fp}", break_loop=False)
        start = self.args.get("start_line")
        end = self.args.get("end_line")
        with open(fp, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        if start is not None or end is not None:
            s = (int(start) - 1) if start else 0
            e = int(end) if end else len(lines)
            lines = lines[s:e]
        content = "".join(lines)
        if len(content) > 100000:
            content = content[:100000] + "\n... (truncated)"
        return Response(message=content, break_loop=False)

    def _py_write(self) -> Response:
        fp = self.args.get("file_path", "")
        content = self.args.get("content", "")
        if not fp:
            return Response(message="No file_path provided", break_loop=False)
        os.makedirs(os.path.dirname(fp) or ".", exist_ok=True)
        with open(fp, "w", encoding="utf-8") as f:
            f.write(content)
        audit_log(action="file_ops.write", params={"file_path": fp, "size": len(content)}, result="ok", is_write=True)
        return Response(message=f"Written {len(content)} bytes to {fp}", break_loop=False)

    def _py_edit(self) -> Response:
        fp = self.args.get("file_path", "")
        old = self.args.get("old_string", "")
        new = self.args.get("new_string", "")
        replace_all = self.args.get("replace_all", False)
        if not fp or not os.path.isfile(fp):
            return Response(message=f"File not found: {fp}", break_loop=False)
        with open(fp, "r", encoding="utf-8", errors="replace") as f:
            text = f.read()
        count = text.count(old)
        if count == 0:
            return Response(message=f"old_string not found in {fp}", break_loop=False)
        if count > 1 and not replace_all:
            return Response(message=f"old_string found {count} times — set replace_all=true or add more context", break_loop=False)
        result = text.replace(old, new) if replace_all else text.replace(old, new, 1)
        with open(fp, "w", encoding="utf-8") as f:
            f.write(result)
        audit_log(action="file_ops.edit", params={"file_path": fp}, result=f"{count} replacement(s)", is_write=True)
        return Response(message=f"Edited {fp}: {count} replacement(s)", break_loop=False)

    def _py_list(self) -> Response:
        path = self.args.get("path", ".")
        max_depth = int(self.args.get("max_depth", 3))
        entries = []
        for root, dirs, files in os.walk(path):
            depth = root.replace(path, "").count(os.sep)
            if depth >= max_depth:
                dirs.clear()
                continue
            indent = "  " * depth
            entries.append(f"{indent}{os.path.basename(root)}/")
            for f in sorted(files)[:50]:
                entries.append(f"{indent}  {f}")
            if len(entries) > 500:
                entries.append("... (truncated)")
                break
        return Response(message="\n".join(entries), break_loop=False)

    def _py_glob(self) -> Response:
        pattern = self.args.get("pattern", "")
        path = self.args.get("path", ".")
        full = os.path.join(path, pattern) if path else pattern
        matches = sorted(globlib.glob(full, recursive=True))[:200]
        return Response(message="\n".join(matches) if matches else "No matches", break_loop=False)

    def _py_grep(self) -> Response:
        pattern = self.args.get("pattern", "")
        path = self.args.get("path", ".")
        try:
            regex = re.compile(pattern)
        except re.error as e:
            return Response(message=f"Invalid regex: {e}", break_loop=False)
        results = []
        for root, _, files in os.walk(path):
            for fname in files:
                fp = os.path.join(root, fname)
                try:
                    with open(fp, "r", encoding="utf-8", errors="replace") as f:
                        for i, line in enumerate(f, 1):
                            if regex.search(line):
                                results.append(f"{fp}:{i}: {line.rstrip()}")
                                if len(results) > 200:
                                    results.append("... (truncated)")
                                    return Response(message="\n".join(results), break_loop=False)
                except (PermissionError, IsADirectoryError):
                    pass
        return Response(message="\n".join(results) if results else "No matches", break_loop=False)

    def _py_grep_files(self) -> Response:
        pattern = self.args.get("pattern", "")
        path = self.args.get("path", ".")
        try:
            regex = re.compile(pattern)
        except re.error as e:
            return Response(message=f"Invalid regex: {e}", break_loop=False)
        files_found = []
        for root, _, files in os.walk(path):
            for fname in files:
                fp = os.path.join(root, fname)
                try:
                    with open(fp, "r", encoding="utf-8", errors="replace") as f:
                        if any(regex.search(line) for line in f):
                            files_found.append(fp)
                            if len(files_found) > 100:
                                return Response(message="\n".join(files_found) + "\n... (truncated)", break_loop=False)
                except (PermissionError, IsADirectoryError):
                    pass
        return Response(message="\n".join(files_found) if files_found else "No matches", break_loop=False)

    def _py_bash(self) -> Response:
        cmd = self.args.get("command", "")
        cwd = self.args.get("cwd")
        timeout = min(int(self.args.get("timeout_ms", 30000)) / 1000, 60)
        if not cmd:
            return Response(message="No command provided", break_loop=False)
        try:
            result = subprocess.run(
                cmd, shell=True, capture_output=True, text=True,
                cwd=cwd, timeout=timeout,
            )
            output = result.stdout
            if result.stderr:
                output += "\nSTDERR:\n" + result.stderr
            if len(output) > 50000:
                output = output[:50000] + "\n... (truncated)"
            audit_log(action="file_ops.bash", params={"command": cmd}, result=f"exit={result.returncode}", is_write=True)
            return Response(message=output or f"(exit code {result.returncode})", break_loop=False)
        except subprocess.TimeoutExpired:
            return Response(message=f"Command timed out after {timeout}s", break_loop=False)

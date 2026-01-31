"""
File Operations Tool - Agent tool wrapper for Rust core file operations.

Allows agents to perform file read/write/edit/search operations
through the Rust WebSocket bridge for low-latency execution.
"""

from python.helpers.tool import Tool, Response
from python.helpers.rust_bridge import get_bridge, is_rust_core_available
from python.helpers.audit import audit_log
import json


class FileOps(Tool):

    async def execute(self, **kwargs) -> Response:
        method = self.args.get("method", self.method or "read")
        bridge = get_bridge()

        # Check if Rust core is available
        if not bridge.is_connected:
            connected = await bridge.connect()
            if not connected:
                return Response(
                    message="Rust core is not available. File operations require the Rust WebSocket server on port 5679.",
                    break_loop=False,
                )

        try:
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
                    timeout_ms=self.args.get("timeout_ms", 120000),
                )
            else:
                return Response(
                    message=f"Unknown file_ops method: {method}",
                    break_loop=False,
                )

            # Audit log
            audit_log(
                action=f"file_ops.{method}",
                params=self.args,
                result=result,
                is_write=method in ("write", "edit", "bash"),
            )

            # Extract and format result
            payload = result.get("payload", {})
            data = payload.get("data", {})

            if payload.get("success", False):
                return Response(
                    message=json.dumps(data, indent=2) if isinstance(data, dict) else str(data),
                    break_loop=False,
                )
            else:
                error = payload.get("error", "Unknown error")
                return Response(message=f"Error: {error}", break_loop=False)

        except Exception as e:
            return Response(message=f"File operation failed: {e}", break_loop=False)

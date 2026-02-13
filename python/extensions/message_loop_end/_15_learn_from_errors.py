import os
import re
import asyncio
from python.helpers.extension import Extension
from agent import LoopData

DATA_NAME_ERROR_LOG = "_error_patterns"
DATA_NAME_FIXED_LOG = "_fixed_patterns"
MAX_ERROR_PATTERNS = 20
ERROR_INDICATORS = [
    "error", "Error", "ERROR",
    "Traceback", "traceback",
    "Exception", "exception",
    "failed", "Failed", "FAILED",
    "Permission denied",
    "No such file",
    "command not found",
    "SyntaxError", "TypeError", "ValueError",
    "ImportError", "ModuleNotFoundError",
    "ConnectionError", "TimeoutError",
    "exit code",
]

# Rust memory API for persistent error learning
_RUST_API_PORT = int(os.environ.get("MEMORY_API_PORT", "37778"))
_RUST_API_BASE = f"http://127.0.0.1:{_RUST_API_PORT}"


class LearnFromErrors(Extension):
    async def execute(self, loop_data: LoopData = LoopData(), **kwargs):
        # Only act if a tool just ran in this iteration
        if not loop_data.last_response:
            return

        # Check recent history for tool results that contain errors
        current_topic = self.agent.history.current
        if not current_topic.messages:
            return

        # Look at the last few messages for tool results with errors
        recent = current_topic.messages[-3:]
        for msg in recent:
            if msg.ai:
                continue
            content = msg.content
            text = self._extract_text(content)
            if not text:
                continue

            # Check if this looks like a tool error
            if not self._looks_like_error(text):
                continue

            # Extract a compact error signature
            signature = self._extract_error_signature(text)
            if not signature:
                continue

            # Get or create error pattern log
            error_log = self.agent.get_data(DATA_NAME_ERROR_LOG) or []

            # Skip if we already know this pattern
            if signature in error_log:
                continue

            # Store the pattern
            error_log.append(signature)
            if len(error_log) > MAX_ERROR_PATTERNS:
                error_log = error_log[-MAX_ERROR_PATTERNS:]
            self.agent.set_data(DATA_NAME_ERROR_LOG, error_log)

            # Inject a reminder into the agent's extras so it sees the
            # accumulated error patterns in its next prompt
            self._update_error_extras(loop_data, error_log)

            # Persist error to Rust memory (fire-and-forget)
            asyncio.create_task(self._persist_error_to_memory(signature))

        # Check if a previously-errored pattern was just fixed
        # (last response succeeded after errors)
        await self._check_if_error_fixed(loop_data)

    def _extract_text(self, content) -> str:
        if isinstance(content, str):
            return content
        if isinstance(content, dict):
            # tool result format: {"tool_name": ..., "tool_result": ...}
            result = content.get("tool_result", "")
            if isinstance(result, str):
                return result
            return str(content)
        return str(content) if content else ""

    def _looks_like_error(self, text: str) -> bool:
        for indicator in ERROR_INDICATORS:
            if indicator in text:
                return True
        # Also check for non-zero exit codes
        if re.search(r"exit\s+code\s*[:\s]+[1-9]", text, re.IGNORECASE):
            return True
        return False

    def _extract_error_signature(self, text: str) -> str:
        # Try to extract the most useful error line
        lines = text.strip().split("\n")

        # Look for the key error line (last Traceback line, or first Error line)
        for line in reversed(lines):
            line = line.strip()
            if not line:
                continue
            # Python tracebacks end with the actual error
            if re.match(r"^\w*(Error|Exception)", line):
                return line[:200]
            # Shell errors
            if "command not found" in line or "No such file" in line:
                return line[:200]
            if "Permission denied" in line:
                return line[:200]

        # Fallback: return first line with an error indicator
        for line in lines:
            line = line.strip()
            if any(ind in line for ind in ERROR_INDICATORS[:6]):
                return line[:200]

        return ""

    def _update_error_extras(self, loop_data: LoopData, error_log: list[str]):
        if not error_log:
            return
        patterns = "\n".join(f"- {p}" for p in error_log[-10:])
        warning = (
            "## Previous Errors (DO NOT REPEAT)\n"
            "The following error patterns occurred in this session. "
            "Do NOT repeat the same commands or approaches that caused them. "
            "Try a different strategy.\n\n"
            f"{patterns}"
        )
        loop_data.extras_persistent["_error_patterns"] = warning

    async def _persist_error_to_memory(self, signature: str):
        """Save error pattern to Rust unlimited memory for cross-session learning."""
        try:
            import aiohttp
            payload = {
                "text": f"# Error Pattern\n{signature}\n\nThis error was encountered during agent operation. If this error recurs, check memory for associated solutions.",
                "obs_type": "error_pattern",
                "title": signature[:80],
                "concepts": ["error", "self-repair"],
            }
            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=2)
            ) as session:
                async with session.post(
                    f"{_RUST_API_BASE}/api/memory/save", json=payload
                ) as resp:
                    return resp.status == 200
        except Exception:
            return False

    async def _check_if_error_fixed(self, loop_data: LoopData):
        """Detect when a previously-errored operation now succeeds.

        If the last tool call succeeded (no error indicators) AND there were
        recent errors, the agent likely just fixed something. Save the fix.
        """
        if not loop_data.last_response:
            return

        error_log = self.agent.get_data(DATA_NAME_ERROR_LOG) or []
        if not error_log:
            return  # No errors to check against

        # Check if the latest response looks successful (no error indicators)
        text = str(loop_data.last_response)[:2000]
        if self._looks_like_error(text):
            return  # Still erroring

        # Get previously fixed patterns to avoid duplicate saves
        fixed_log = self.agent.get_data(DATA_NAME_FIXED_LOG) or []

        # The most recent error might have just been fixed
        latest_error = error_log[-1] if error_log else None
        if latest_error and latest_error not in fixed_log:
            fixed_log.append(latest_error)
            if len(fixed_log) > MAX_ERROR_PATTERNS:
                fixed_log = fixed_log[-MAX_ERROR_PATTERNS:]
            self.agent.set_data(DATA_NAME_FIXED_LOG, fixed_log)

            # Save the error+fix pair to persistent memory
            asyncio.create_task(self._persist_fix_to_memory(latest_error, text[:500]))

            # Reset repair mode in the self-repair engine if active
            try:
                from python.extensions.message_loop_start._20_self_repair_engine import reset_repair_mode
                reset_repair_mode(self.agent)
            except Exception:
                pass

    async def _persist_fix_to_memory(self, error_signature: str, fix_context: str):
        """Save error+solution pair to Rust memory for future self-repair."""
        try:
            import aiohttp
            payload = {
                "text": (
                    f"# Problem\n{error_signature}\n\n"
                    f"# Solution\nThe error was resolved. Context of the fix:\n{fix_context}"
                ),
                "obs_type": "bugfix",
                "title": f"Fix: {error_signature[:60]}",
                "concepts": ["error-fix", "self-repair", "solution"],
            }
            async with aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=2)
            ) as session:
                async with session.post(
                    f"{_RUST_API_BASE}/api/memory/save", json=payload
                ) as resp:
                    return resp.status == 200
        except Exception:
            return False

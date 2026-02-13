import asyncio
from dataclasses import dataclass
import shlex
import time
from python.helpers.tool import Tool, Response
from python.helpers import files, rfc_exchange, projects, runtime
from python.helpers.print_style import PrintStyle
from python.helpers.shell_local import LocalInteractiveSession
from python.helpers.shell_ssh import SSHInteractiveSession
from python.helpers.docker import DockerContainerManager
from python.helpers.strings import truncate_text as truncate_text_string
from python.helpers.messages import truncate_text as truncate_text_agent
import re

# Timeouts for python, nodejs, and terminal runtimes.
CODE_EXEC_TIMEOUTS: dict[str, int] = {
    "first_output_timeout": 15,
    "between_output_timeout": 10,
    "max_exec_timeout": 60,
    "dialog_timeout": 3,
}

# Timeouts for output runtime.
OUTPUT_TIMEOUTS: dict[str, int] = {
    "first_output_timeout": 30,
    "between_output_timeout": 15,
    "max_exec_timeout": 90,
    "dialog_timeout": 3,
}

@dataclass
class ShellWrap:
    id: int
    session: LocalInteractiveSession | SSHInteractiveSession
    running: bool

@dataclass
class State:
    ssh_enabled: bool
    shells: dict[int, ShellWrap]


class CodeExecution(Tool):

    # Common shell prompt regex patterns (add more as needed)
    prompt_patterns = [
        re.compile(r"\\(venv\\).+[$#] ?$"),  # (venv) ...$ or (venv) ...#
        re.compile(r"root@[^:]+:[^#]+# ?$"),  # root@container:~#
        re.compile(r"[a-zA-Z0-9_.-]+@[^:]+:[^$#]+[$#] ?$"),  # user@host:~$
        re.compile(r"\(?.*\)?\s*PS\s+[^>]+> ?$"),  # PowerShell prompt like (base) PS C:\...>
    ]
    # potential dialog detection
    dialog_patterns = [
        re.compile(r"Y/N", re.IGNORECASE),  # Y/N anywhere in line
        re.compile(r"yes/no", re.IGNORECASE),  # yes/no anywhere in line
        re.compile(r":\s*$"),  # line ending with colon
        re.compile(r"\?\s*$"),  # line ending with question mark
    ]

    async def execute(self, **kwargs) -> Response:

        await self.agent.handle_intervention()  # wait for intervention and handle it, if paused

        runtime = self.args.get("runtime", "").lower().strip()
        session = int(self.args.get("session", 0))
        self.allow_running = bool(self.args.get("allow_running", False))

        # Accept "command" as alias for "code" (models sometimes use the wrong key)
        code = self.args.get("code") or self.args.get("command", "")

        if runtime == "python":
            response = await self.execute_python_code(
                code=code, session=session
            )
        elif runtime == "nodejs":
            response = await self.execute_nodejs_code(
                code=code, session=session
            )
        elif runtime == "terminal":
            response = await self.execute_terminal_command(
                command=code, session=session
            )
        elif runtime == "output":
            response = await self.get_terminal_output(
                session=session, timeouts=OUTPUT_TIMEOUTS
            )
        elif runtime == "reset":
            response = await self.reset_terminal(session=session)
        else:
            response = self.agent.read_prompt(
                "fw.code.runtime_wrong.md", runtime=runtime
            )

        if not response:
            response = self.agent.read_prompt(
                "fw.code.info.md", info=self.agent.read_prompt("fw.code.no_output.md")
            )
        return Response(message=response, break_loop=False)

    def get_log_object(self):
        return self.agent.context.log.log(
            type="code_exe",
            heading=self.get_heading(),
            content="",
            kvps=self.args,
        )

    def get_heading(self, text: str = ""):
        if not text:
            text = f"{self.name} - {self.args['runtime'] if 'runtime' in self.args else 'unknown'}"
        # text = truncate_text_string(text, 60) # don't truncate here, log.py takes care of it
        session = self.args.get("session", None)
        session_text = f"[{session}] " if session or session == 0 else ""
        return f"icon://terminal {session_text}{text}"

    async def after_execution(self, response, **kwargs):
        self.agent.hist_add_tool_result(self.name, response.message, **(response.additional or {}))

    async def prepare_state(self, reset=False, session: int | None = None):
        self.state: State | None = self.agent.get_data("_cet_state")
        force_local = bool(self.agent.data.get("_code_exec_force_local", False))
        # always reset state when ssh_enabled changes
        if not self.state or self.state.ssh_enabled != self.agent.config.code_exec_ssh_enabled:
            # initialize shells dictionary if not exists
            shells: dict[int, ShellWrap] = {}
        else:
            shells = self.state.shells.copy()

        # Detect and remove stale/dead sessions before proceeding
        if session is not None and session in shells and not reset:
            shell_wrap = shells[session]
            if self._is_session_dead(shell_wrap):
                PrintStyle.warning(f"Detected dead shell session {session}, resetting.")
                try:
                    await shell_wrap.session.close()
                except Exception:
                    pass
                del shells[session]

        # Only reset the specified session if provided
        if reset and session is not None and session in shells:
            try:
                await shells[session].session.close()
            except Exception:
                pass
            del shells[session]
        elif reset and not session:
            # Close all sessions if full reset requested
            for s in list(shells.keys()):
                try:
                    await shells[s].session.close()
                except Exception:
                    pass
            shells = {}

        # initialize local or remote interactive shell interface for session 0 if needed
        if session is not None and session not in shells:
            shell: LocalInteractiveSession | SSHInteractiveSession
            if self.agent.config.code_exec_ssh_enabled and not force_local:
                pswd = (
                    self.agent.config.code_exec_ssh_pass
                    if self.agent.config.code_exec_ssh_pass
                    else await rfc_exchange.get_root_password()
                )
                shell = SSHInteractiveSession(
                    self.agent.context.log,
                    self.agent.config.code_exec_ssh_addr,
                    self.agent.config.code_exec_ssh_port,
                    self.agent.config.code_exec_ssh_user,
                    pswd,
                    cwd=self.get_cwd(),
                )
            else:
                shell = LocalInteractiveSession(cwd=self.get_cwd())

            shells[session] = ShellWrap(id=session, session=shell, running=False)
            try:
                await shell.connect()
            except Exception as e:
                # Common failure mode: RFC SSH not running (e.g. localhost:55022).
                # Fall back to a local PTY shell so code execution keeps working.
                if isinstance(shell, SSHInteractiveSession):
                    PrintStyle.warning(
                        f"SSH shell connect failed ({self.agent.config.code_exec_ssh_addr}:{self.agent.config.code_exec_ssh_port}): {e}. Falling back to local shell."
                    )
                    try:
                        await shell.close()
                    except Exception:
                        pass
                    self.agent.set_data("_code_exec_force_local", True)
                    shell = LocalInteractiveSession(cwd=self.get_cwd())
                    shells[session] = ShellWrap(id=session, session=shell, running=False)
                    await shell.connect()
                else:
                    raise

        self.state = State(shells=shells, ssh_enabled=self.agent.config.code_exec_ssh_enabled)
        self.agent.set_data("_cet_state", self.state)
        return self.state

    async def execute_python_code(self, session: int, code: str, reset: bool = False):
        # File Guard: block worker agents from writing protected files via Python
        py_guard = self._check_file_guard_python(code)
        if py_guard and py_guard["blocked"]:
            denial_msg = f"[SYSTEM: {py_guard['reason']}]"
            PrintStyle(font_color="#FF4444", bold=True).print(
                f"[File Guard] BLOCKED python write: {code[:100]}"
            )
            self.log = self.get_log_object()
            self.log.update(content=denial_msg)
            return denial_msg

        escaped_code = shlex.quote(code)
        command = f"ipython -c {escaped_code}"
        prefix = "python> " + self.format_command_for_output(code) + "\n\n"
        return await self.terminal_session(session, command, reset, prefix)

    async def execute_nodejs_code(self, session: int, code: str, reset: bool = False):
        escaped_code = shlex.quote(code)
        command = f"node /exe/node_eval.js {escaped_code}"
        prefix = "node> " + self.format_command_for_output(code) + "\n\n"
        return await self.terminal_session(session, command, reset, prefix)

    async def execute_terminal_command(
        self, session: int, command: str, reset: bool = False
    ):
        # Sandbox Guard: block ALL agents from accessing outside project directory
        sandbox_result = self._check_sandbox(command)
        if sandbox_result and sandbox_result["blocked"]:
            denial_msg = f"[SYSTEM: {sandbox_result['reason']}]"
            PrintStyle(font_color="#FF4444", bold=True).print(
                f"[Sandbox] BLOCKED: {command[:100]}"
            )
            self.log = self.get_log_object()
            self.log.update(content=denial_msg)
            return denial_msg

        # File Guard: block worker agents from modifying protected server files
        file_guard_result = self._check_file_guard(command)
        if file_guard_result and file_guard_result["blocked"]:
            denial_msg = f"[SYSTEM: {file_guard_result['reason']}]"
            PrintStyle(font_color="#FF4444", bold=True).print(
                f"[File Guard] BLOCKED: {command[:100]}"
            )
            self.log = self.get_log_object()
            self.log.update(content=denial_msg)
            return denial_msg

        # Server Guard: intercept commands that would kill the server
        guard_result = self._check_server_guard(command)
        if guard_result and not guard_result["allowed"]:
            denial_msg = (
                f"[SYSTEM: {guard_result['reason']}]\n\n"
                f"Instead of killing the server process directly, you can:\n"
                f"1. Use the /restart API endpoint: curl -X POST http://localhost:9009/restart\n"
                f"2. Ask the user for a shutdown permission token via the Security tab\n"
                f"3. If you have a valid token, the command will be allowed automatically"
            )
            PrintStyle(font_color="#FF4444", bold=True).print(
                f"[Server Guard] BLOCKED: {command[:100]}"
            )
            self.log = self.get_log_object()
            self.log.update(content=denial_msg)
            return denial_msg

        if guard_result and guard_result["allowed"] and guard_result["is_server_kill"]:
            PrintStyle(font_color="#FFA500", bold=True).print(
                f"[Server Guard] ALLOWED shutdown ({guard_result['uses_remaining']} uses left): {command[:100]}"
            )

        prefix = ("bash>" if not runtime.is_windows() or self.agent.config.code_exec_ssh_enabled else "PS>") + self.format_command_for_output(command) + "\n\n"
        return await self.terminal_session(session, command, reset, prefix)

    def _check_sandbox(self, command: str) -> dict | None:
        """Check command against project-directory sandbox. Applies to ALL agents."""
        try:
            from python.helpers.file_guard import check_command_sandbox
            return check_command_sandbox(command)
        except Exception as e:
            PrintStyle.warning(f"[Sandbox] Check failed: {e}")
            return None

    def _check_file_guard(self, command: str) -> dict | None:
        """Check command against File Guard. Blocks worker agents from modifying protected files."""
        try:
            from python.helpers.file_guard import check_command
            return check_command(command, agent=self.agent)
        except Exception as e:
            PrintStyle.warning(f"[File Guard] Check failed: {e}")
            return None

    def _check_file_guard_python(self, code: str) -> dict | None:
        """Check Python code against File Guard."""
        try:
            from python.helpers.file_guard import check_python_code
            return check_python_code(code, agent=self.agent)
        except Exception as e:
            PrintStyle.warning(f"[File Guard] Python check failed: {e}")
            return None

    def _check_server_guard(self, command: str) -> dict | None:
        """Check command against Server Guard. Returns None if guard unavailable."""
        try:
            from python.cli_monitor.server_guard import ServerGuard
            guard = ServerGuard.get()
            return guard.check_command(command)
        except Exception as e:
            PrintStyle.warning(f"[Server Guard] Check failed: {e}")
            return None

    async def terminal_session(
        self, session: int, command: str, reset: bool = False, prefix: str = "", timeouts: dict | None = None
    ):

        self.state = await self.prepare_state(reset=reset, session=session)

        await self.agent.handle_intervention()  # wait for intervention and handle it, if paused

        # Check if session is running and handle it
        if not self.allow_running:
            if response := await self.handle_running_session(session):
                return response
        
        # try again on lost connection (attempt 0 = first try, attempt 1 = retry after reset)
        for attempt in range(2):
            try:

                self.state.shells[session].running = True
                await self.state.shells[session].session.send_command(command)

                locl = (
                    " (local)"
                    if isinstance(self.state.shells[session].session, LocalInteractiveSession)
                    else (
                        " (remote)"
                        if isinstance(self.state.shells[session].session, SSHInteractiveSession)
                        else " (unknown)"
                    )
                )

                PrintStyle(
                    background_color="white", font_color="#1B4F72", bold=True
                ).print(f"{self.agent.agent_name} code execution output{locl}")
                return await self.get_terminal_output(session=session, prefix=prefix, timeouts=(timeouts or CODE_EXEC_TIMEOUTS))

            except Exception as e:
                if attempt == 0:
                    # first failure: reset connection and retry
                    PrintStyle.error(f"Shell session error, resetting: {e}")
                    await self.prepare_state(reset=True, session=session)
                    continue
                else:
                    # second failure: give up
                    raise e

    def format_command_for_output(self, command: str):
        # truncate long commands
        short_cmd = command[:200]
        # normalize whitespace for cleaner output
        short_cmd = " ".join(short_cmd.split())
        # replace any sequence of ', ", or ` with a single '
        # short_cmd = re.sub(r"['\"`]+", "'", short_cmd) # no need anymore
        # final length
        short_cmd = truncate_text_string(short_cmd, 100)
        return f"{short_cmd}"

    async def get_terminal_output(
        self,
        session=0,
        reset_full_output=True,
        first_output_timeout=30,  # Wait up to x seconds for first output
        between_output_timeout=15,  # Wait up to x seconds between outputs
        dialog_timeout=5,  # potential dialog detection timeout
        max_exec_timeout=180,  # hard cap on total runtime
        sleep_time=0.1,
        prefix="",
        timeouts: dict | None = None,
    ):

        # if not self.state:
        self.state = await self.prepare_state(session=session)

        # Override timeouts if a dict is provided
        if timeouts:
            first_output_timeout = timeouts.get("first_output_timeout", first_output_timeout)
            between_output_timeout = timeouts.get("between_output_timeout", between_output_timeout)
            dialog_timeout = timeouts.get("dialog_timeout", dialog_timeout)
            max_exec_timeout = timeouts.get("max_exec_timeout", max_exec_timeout)

        start_time = time.time()
        last_output_time = start_time
        full_output = ""
        truncated_output = ""
        got_output = False

        # if prefix, log right away
        if prefix:
            self.log.update(content=prefix)

        while True:
            await asyncio.sleep(sleep_time)
            full_output, partial_output = await self.state.shells[session].session.read_output(
                timeout=1, reset_full_output=reset_full_output
            )
            reset_full_output = False  # only reset once

            await self.agent.handle_intervention()

            now = time.time()
            if partial_output:
                PrintStyle(font_color="#85C1E9").stream(partial_output)
                # full_output += partial_output # Append new output
                truncated_output = self.fix_full_output(full_output)
                self.set_progress(truncated_output)
                heading = self.get_heading_from_output(truncated_output, 0)
                self.log.update(content=prefix + truncated_output, heading=heading)
                last_output_time = now
                got_output = True

                # Check for shell prompt at the end of output
                last_lines = (
                    truncated_output.splitlines()[-3:] if truncated_output else []
                )
                last_lines.reverse()
                for idx, line in enumerate(last_lines):
                    for pat in self.prompt_patterns:
                        if pat.search(line.strip()):
                            PrintStyle.info(
                                "Detected shell prompt, returning output early."
                            )
                            last_lines.reverse()
                            heading = self.get_heading_from_output(
                                "\n".join(last_lines), idx + 1, True
                            )
                            self.log.update(heading=heading)
                            self.mark_session_idle(session)
                            return truncated_output

            # Check for max execution time
            if now - start_time > max_exec_timeout:
                sysinfo = self.agent.read_prompt(
                    "fw.code.max_time.md", timeout=max_exec_timeout
                )
                response = self.agent.read_prompt("fw.code.info.md", info=sysinfo)
                if truncated_output:
                    response = truncated_output + "\n\n" + response
                PrintStyle.warning(sysinfo)
                heading = self.get_heading_from_output(truncated_output, 0)
                self.log.update(content=prefix + response, heading=heading)
                return response

            # Waiting for first output
            if not got_output:
                if now - start_time > first_output_timeout:
                    sysinfo = self.agent.read_prompt(
                        "fw.code.no_out_time.md", timeout=first_output_timeout
                    )
                    response = self.agent.read_prompt("fw.code.info.md", info=sysinfo)
                    PrintStyle.warning(sysinfo)
                    self.log.update(content=prefix + response)
                    return response
            else:
                # Waiting for more output after first output
                if now - last_output_time > between_output_timeout:
                    sysinfo = self.agent.read_prompt(
                        "fw.code.pause_time.md", timeout=between_output_timeout
                    )
                    response = self.agent.read_prompt("fw.code.info.md", info=sysinfo)
                    if truncated_output:
                        response = truncated_output + "\n\n" + response
                    PrintStyle.warning(sysinfo)
                    heading = self.get_heading_from_output(truncated_output, 0)
                    self.log.update(content=prefix + response, heading=heading)
                    return response

                # potential dialog detection
                if now - last_output_time > dialog_timeout:
                    # Check for dialog prompt at the end of output
                    last_lines = (
                        truncated_output.splitlines()[-2:] if truncated_output else []
                    )
                    for line in last_lines:
                        for pat in self.dialog_patterns:
                            if pat.search(line.strip()):
                                PrintStyle.info(
                                    "Detected dialog prompt, returning output early."
                                )

                                sysinfo = self.agent.read_prompt(
                                    "fw.code.pause_dialog.md", timeout=dialog_timeout
                                )
                                response = self.agent.read_prompt(
                                    "fw.code.info.md", info=sysinfo
                                )
                                if truncated_output:
                                    response = truncated_output + "\n\n" + response
                                PrintStyle.warning(sysinfo)
                                heading = self.get_heading_from_output(
                                    truncated_output, 0
                                )
                                self.log.update(
                                    content=prefix + response, heading=heading
                                )
                                return response

    async def handle_running_session(
        self,
        session=0,
        reset_full_output=True, 
        prefix=""
    ):
        if not self.state or session not in self.state.shells:
            return None
        if not self.state.shells[session].running:
            return None
        
        full_output, _ = await self.state.shells[session].session.read_output(
            timeout=1, reset_full_output=reset_full_output
        )
        truncated_output = self.fix_full_output(full_output)
        self.set_progress(truncated_output)
        heading = self.get_heading_from_output(truncated_output, 0)

        last_lines = (
            truncated_output.splitlines()[-3:] if truncated_output else []
        )
        last_lines.reverse()
        for idx, line in enumerate(last_lines):
            for pat in self.prompt_patterns:
                if pat.search(line.strip()):
                    PrintStyle.info(
                        "Detected shell prompt, returning output early."
                    )
                    self.mark_session_idle(session)
                    return None

        has_dialog = False 
        for line in last_lines:
            for pat in self.dialog_patterns:
                if pat.search(line.strip()):
                    has_dialog = True
                    break
            if has_dialog:
                break

        if has_dialog:
            sys_info = self.agent.read_prompt("fw.code.pause_dialog.md", timeout=1)       
        else:
            sys_info = self.agent.read_prompt("fw.code.running.md", session=session)

        response = self.agent.read_prompt("fw.code.info.md", info=sys_info)
        if truncated_output:
            response = truncated_output + "\n\n" + response
        PrintStyle(font_color="#FFA500", bold=True).print(response)
        self.log.update(content=prefix + response, heading=heading)
        return response
    
    def mark_session_idle(self, session: int = 0):
        # Mark session as idle - command finished
        if self.state and session in self.state.shells:
            self.state.shells[session].running = False

    def _is_session_dead(self, shell_wrap: ShellWrap) -> bool:
        """Check if the underlying PTY/SSH process has died."""
        session = shell_wrap.session
        # Local PTY session: check if the subprocess is still alive
        if isinstance(session, LocalInteractiveSession):
            if session.session and session.session._proc:
                proc = session.session._proc
                # returncode is set when process has exited
                if getattr(proc, "returncode", None) is not None:
                    return True
            elif not session.session:
                return True
        # SSH session: check if transport is alive
        elif isinstance(session, SSHInteractiveSession):
            try:
                if hasattr(session, "ssh") and session.ssh:
                    transport = session.ssh.get_transport()
                    if transport is None or not transport.is_active():
                        return True
                elif not hasattr(session, "ssh") or not session.ssh:
                    return True
            except Exception:
                return True
        return False

    async def reset_terminal(self, session=0, reason: str | None = None):
        # Print the reason for the reset to the console if provided
        if reason:
            PrintStyle(font_color="#FFA500", bold=True).print(
                f"Resetting terminal session {session}... Reason: {reason}"
            )
        else:
            PrintStyle(font_color="#FFA500", bold=True).print(
                f"Resetting terminal session {session}..."
            )

        # Only reset the specified session while preserving others
        await self.prepare_state(reset=True, session=session)
        response = self.agent.read_prompt(
            "fw.code.info.md", info=self.agent.read_prompt("fw.code.reset.md")
        )
        self.log.update(content=response)
        return response

    def get_heading_from_output(self, output: str, skip_lines=0, done=False):
        done_icon = " icon://done_all" if done else ""

        if not output:
            return self.get_heading() + done_icon

        # find last non-empty line with skip
        lines = output.splitlines()
        # Start from len(lines) - skip_lines - 1 down to 0
        for i in range(len(lines) - skip_lines - 1, -1, -1):
            line = lines[i].strip()
            if not line:
                continue
            return self.get_heading(line) + done_icon

        return self.get_heading() + done_icon

    def fix_full_output(self, output: str):
        # remove any single byte \xXX escapes
        output = re.sub(r"(?<!\\)\\x[0-9A-Fa-f]{2}", "", output)
        # Strip every line of output before truncation
        # output = "\n".join(line.strip() for line in output.splitlines())
        output = truncate_text_agent(agent=self.agent, output=output, threshold=1000000) # ~1MB, larger outputs should be dumped to file, not read from terminal
        return output

    def get_cwd(self):
        project_name = projects.get_context_project_name(self.agent.context)
        if not project_name:
            return None
        project_path = projects.get_project_folder(project_name)
        normalized = files.normalize_a0_path(project_path)
        return normalized
        

        

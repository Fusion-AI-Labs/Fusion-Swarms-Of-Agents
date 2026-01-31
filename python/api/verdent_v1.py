"""
Verdent AI Verify Loop Integration
Implements automated verification pipeline: lint -> type-check -> format -> security -> test -> browser verify

Subagents:
  @Verifier   - Correctness checking (runs tools, validates exit codes)
  @Explorer   - Repository discovery (finds relevant files/modules for scoping)
  @Code-reviewer - Quality analysis (reviews diffs, suggests improvements)

Supports configurable coverage:
  - "full"    - scan the entire project
  - "changed" - only files changed since last commit (git diff)
  - "module"  - a specific module/directory path
"""

import subprocess
import os
import json
import shutil
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionVerdent")

PROJECT_ROOT = Path(__file__).parent.parent.parent

# ---------------------------------------------------------------------------
# Verification tool configs
# ---------------------------------------------------------------------------
VERIFY_TOOLS: Dict[str, Dict[str, Any]] = {
    'python_lint': {
        'cmd': ['python', '-m', 'pylint'],
        'label': 'Python Lint (pylint)',
        'language': 'python',
        'category': 'lint',
    },
    'python_format': {
        'cmd': ['python', '-m', 'black', '--check'],
        'label': 'Python Format (black)',
        'language': 'python',
        'category': 'format',
    },
    'python_type': {
        'cmd': ['python', '-m', 'mypy'],
        'label': 'Python Type Check (mypy)',
        'language': 'python',
        'category': 'typecheck',
    },
    'python_security': {
        'cmd': ['python', '-m', 'bandit', '-r'],
        'label': 'Security Scan (bandit)',
        'language': 'python',
        'category': 'security',
    },
    'python_test': {
        'cmd': ['python', '-m', 'pytest'],
        'label': 'Python Tests (pytest)',
        'language': 'python',
        'category': 'test',
    },
    'rust_fmt': {
        'cmd': ['cargo', 'fmt', '--check'],
        'label': 'Rust Format',
        'language': 'rust',
        'category': 'format',
    },
    'rust_clippy': {
        'cmd': ['cargo', 'clippy', '--', '-D', 'warnings'],
        'label': 'Rust Clippy',
        'language': 'rust',
        'category': 'lint',
    },
    'rust_test': {
        'cmd': ['cargo', 'test'],
        'label': 'Rust Tests',
        'language': 'rust',
        'category': 'test',
    },
    'rust_build': {
        'cmd': ['cargo', 'build'],
        'label': 'Rust Build',
        'language': 'rust',
        'category': 'build',
    },
}

# ---------------------------------------------------------------------------
# Verdent subagent definitions
# ---------------------------------------------------------------------------
SUBAGENTS: Dict[str, Dict[str, Any]] = {
    'verifier': {
        'name': '@Verifier',
        'description': (
            'Correctness-checking subagent. Runs the configured verification '
            'tools against the target scope, captures exit codes, parses '
            'structured output (JSON where available), and decides pass/fail. '
            'When verification fails it emits a structured fix-request that '
            'can be consumed by downstream agents.'
        ),
        'capabilities': [
            'Run lint / type-check / format / security / test tools',
            'Parse structured JSON and line-based tool output',
            'Determine pass/fail per tool and aggregate result',
            'Emit structured fix-request payloads on failure',
        ],
    },
    'explorer': {
        'name': '@Explorer',
        'description': (
            'Repository discovery subagent. Scans the project tree to locate '
            'relevant source files, modules, config files, and test suites. '
            'Provides scoping information so the Verifier only checks what is '
            'necessary (e.g. changed files, a single module, or the full repo).'
        ),
        'capabilities': [
            'Walk directory tree and classify files by language',
            'Detect changed files via git diff / git status',
            'Identify test directories and config files',
            'Provide scoped file lists for targeted verification',
        ],
    },
    'code-reviewer': {
        'name': '@Code-reviewer',
        'description': (
            'Quality analysis subagent. Reviews code diffs and verification '
            'results to provide human-readable feedback on code quality, '
            'complexity, naming, architecture concerns, and potential bugs '
            'that automated tools might miss.'
        ),
        'capabilities': [
            'Diff-aware code review (changed lines only)',
            'Complexity and maintainability analysis',
            'Naming and style consistency checks',
            'Architecture and dependency concern flagging',
        ],
    },
}

# ---------------------------------------------------------------------------
# In-memory state
# ---------------------------------------------------------------------------
_verify_history: List[Dict[str, Any]] = []

_verdent_config: Dict[str, Any] = {
    'default_scope': 'full',
    'default_tools': list(VERIFY_TOOLS.keys()),
    'max_retries': 3,
    'tool_timeout_seconds': 60,
    'auto_fix': False,
    'parallel': False,
    'stop_on_first_failure': False,
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _tool_installed(cmd_parts: List[str]) -> bool:
    """Check whether the first executable in *cmd_parts* is available on PATH."""
    exe = cmd_parts[0]
    return shutil.which(exe) is not None


def _resolve_target(scope: str, module_path: Optional[str] = None) -> str:
    """Return the filesystem target path for the given scope."""
    if scope == 'module' and module_path:
        resolved = (PROJECT_ROOT / module_path).resolve()
        if not str(resolved).startswith(str(PROJECT_ROOT.resolve())):
            raise ValueError('module_path must be inside the project root')
        return str(resolved)
    if scope == 'changed':
        return _get_changed_files()
    # scope == 'full' or fallback
    return str(PROJECT_ROOT)


def _get_changed_files() -> str:
    """Return a space-separated list of files changed since last commit."""
    try:
        result = subprocess.run(
            ['git', 'diff', '--name-only', 'HEAD'],
            capture_output=True,
            text=True,
            timeout=15,
            cwd=str(PROJECT_ROOT),
        )
        files = result.stdout.strip()
        if not files:
            # Fall back to staged files
            result = subprocess.run(
                ['git', 'diff', '--name-only', '--cached'],
                capture_output=True,
                text=True,
                timeout=15,
                cwd=str(PROJECT_ROOT),
            )
            files = result.stdout.strip()
        return files if files else str(PROJECT_ROOT)
    except Exception:
        return str(PROJECT_ROOT)


def _run_tool(tool_key: str, target: str, timeout: int = 60) -> Dict[str, Any]:
    """
    Execute a single verification tool via subprocess.

    Returns a dict with keys: tool, label, status, exit_code, stdout, stderr,
    passed, duration_ms.
    """
    tool_cfg = VERIFY_TOOLS.get(tool_key)
    if tool_cfg is None:
        return {
            'tool': tool_key,
            'label': tool_key,
            'status': 'unknown_tool',
            'exit_code': -1,
            'stdout': '',
            'stderr': f'Unknown tool key: {tool_key}',
            'passed': False,
            'duration_ms': 0,
        }

    if not _tool_installed(tool_cfg['cmd']):
        return {
            'tool': tool_key,
            'label': tool_cfg['label'],
            'status': 'not_installed',
            'exit_code': -1,
            'stdout': '',
            'stderr': f'{tool_cfg["cmd"][0]} is not installed or not on PATH',
            'passed': False,
            'duration_ms': 0,
        }

    # Build the full command.  For tools that accept a target path/file list,
    # append it.  For cargo-based tools the target is the cwd instead.
    cmd = list(tool_cfg['cmd'])
    cwd = str(PROJECT_ROOT)

    if tool_cfg['language'] == 'rust':
        rust_core = PROJECT_ROOT / 'rust_core'
        if rust_core.is_dir():
            cwd = str(rust_core)
        # cargo commands don't take a trailing path argument
    else:
        # Append target files/directory for Python tools
        if target and target != str(PROJECT_ROOT):
            # If target contains multiple files (space-separated), split them
            for part in target.split():
                cmd.append(part)
        else:
            cmd.append(str(PROJECT_ROOT / 'python'))

    start = datetime.now(timezone.utc)
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd,
        )
        duration_ms = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)
        passed = proc.returncode == 0
        return {
            'tool': tool_key,
            'label': tool_cfg['label'],
            'status': 'passed' if passed else 'failed',
            'exit_code': proc.returncode,
            'stdout': proc.stdout[:4000] if proc.stdout else '',
            'stderr': proc.stderr[:4000] if proc.stderr else '',
            'passed': passed,
            'duration_ms': duration_ms,
        }
    except subprocess.TimeoutExpired:
        duration_ms = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)
        return {
            'tool': tool_key,
            'label': tool_cfg['label'],
            'status': 'timeout',
            'exit_code': -1,
            'stdout': '',
            'stderr': f'Tool timed out after {timeout}s',
            'passed': False,
            'duration_ms': duration_ms,
        }
    except FileNotFoundError:
        return {
            'tool': tool_key,
            'label': tool_cfg['label'],
            'status': 'not_installed',
            'exit_code': -1,
            'stdout': '',
            'stderr': f'{cmd[0]} not found',
            'passed': False,
            'duration_ms': 0,
        }
    except Exception as exc:
        duration_ms = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)
        return {
            'tool': tool_key,
            'label': tool_cfg['label'],
            'status': 'error',
            'exit_code': -1,
            'stdout': '',
            'stderr': str(exc)[:2000],
            'passed': False,
            'duration_ms': duration_ms,
        }


# ---------------------------------------------------------------------------
# Route registration
# ---------------------------------------------------------------------------

def register_verdent_routes(app):
    """Register Verdent AI verify loop API routes."""

    @app.route('/api/verdent/status', methods=['GET'])
    async def verdent_status():
        """Return Verdent integration status and available tools."""
        tools_status = {}
        for key, cfg in VERIFY_TOOLS.items():
            tools_status[key] = {
                'label': cfg['label'],
                'language': cfg['language'],
                'category': cfg['category'],
                'installed': _tool_installed(cfg['cmd']),
            }
        return {
            'ok': True,
            'service': 'verdent-verify-loop',
            'version': '1.0.0',
            'project_root': str(PROJECT_ROOT),
            'tools': tools_status,
            'subagents': list(SUBAGENTS.keys()),
            'history_count': len(_verify_history),
            'config': _verdent_config,
        }

    @app.route('/api/verdent/verify', methods=['POST'])
    async def verdent_run_verification():
        """
        Run the full verification pipeline.

        Request body (JSON):
            scope       : "full" | "changed" | "module"  (default: from config)
            module_path : str   - required when scope == "module"
            tools       : list  - tool keys to run (default: all from config)
            max_retries : int   - retry failing tools up to N times (default: from config)

        Returns JSON with per-tool results, aggregate pass/fail, and timing.
        """
        from flask import request

        body = request.get_json(silent=True) or {}
        scope = body.get('scope', _verdent_config['default_scope'])
        module_path = body.get('module_path')
        tools = body.get('tools', _verdent_config['default_tools'])
        max_retries = body.get('max_retries', _verdent_config['max_retries'])
        timeout = _verdent_config['tool_timeout_seconds']

        # Validate tool keys
        invalid_tools = [t for t in tools if t not in VERIFY_TOOLS]
        if invalid_tools:
            return {
                'ok': False,
                'error': f'Unknown tool(s): {", ".join(invalid_tools)}',
                'valid_tools': list(VERIFY_TOOLS.keys()),
            }, 400

        # Resolve target
        try:
            target = _resolve_target(scope, module_path)
        except ValueError as ve:
            return {'ok': False, 'error': str(ve)}, 400

        run_id = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        pipeline_start = datetime.now(timezone.utc)
        results: List[Dict[str, Any]] = []
        all_passed = True

        for tool_key in tools:
            retries_left = max_retries
            tool_result = _run_tool(tool_key, target, timeout=timeout)

            # Retry loop: re-run failing tools up to max_retries times
            while not tool_result['passed'] and retries_left > 0:
                tool_result['status'] = 'retrying'
                retries_left -= 1
                tool_result = _run_tool(tool_key, target, timeout=timeout)

            tool_result['retries_used'] = max_retries - retries_left
            results.append(tool_result)

            if not tool_result['passed']:
                all_passed = False
                if _verdent_config.get('stop_on_first_failure'):
                    break

        pipeline_duration_ms = int(
            (datetime.now(timezone.utc) - pipeline_start).total_seconds() * 1000
        )

        summary = {
            'run_id': run_id,
            'timestamp': pipeline_start.isoformat(),
            'scope': scope,
            'module_path': module_path,
            'target': target[:200],
            'tools_requested': tools,
            'all_passed': all_passed,
            'total_tools': len(results),
            'passed_count': sum(1 for r in results if r['passed']),
            'failed_count': sum(1 for r in results if not r['passed']),
            'pipeline_duration_ms': pipeline_duration_ms,
            'results': results,
        }

        # Store in history (keep last 100 runs)
        _verify_history.append(summary)
        if len(_verify_history) > 100:
            _verify_history.pop(0)

        return {'ok': True, **summary}

    @app.route('/api/verdent/verify/tool', methods=['POST'])
    async def verdent_run_single_tool():
        """
        Run a single verification tool.

        Request body (JSON):
            tool   : str - one of the VERIFY_TOOLS keys
            target : str - path relative to PROJECT_ROOT (default: "python/")
        """
        from flask import request

        body = request.get_json(silent=True) or {}
        tool_key = body.get('tool')
        target_rel = body.get('target', 'python/')

        if not tool_key:
            return {'ok': False, 'error': 'Missing required field: tool'}, 400

        if tool_key not in VERIFY_TOOLS:
            return {
                'ok': False,
                'error': f'Unknown tool: {tool_key}',
                'valid_tools': list(VERIFY_TOOLS.keys()),
            }, 400

        target = str((PROJECT_ROOT / target_rel).resolve())
        # Prevent path traversal
        if not target.startswith(str(PROJECT_ROOT.resolve())):
            return {'ok': False, 'error': 'target must be inside project root'}, 400

        timeout = _verdent_config['tool_timeout_seconds']
        result = _run_tool(tool_key, target, timeout=timeout)

        return {'ok': True, **result}

    @app.route('/api/verdent/history', methods=['GET'])
    async def verdent_get_history():
        """
        Return verification run history.

        Query params:
            limit  : int - max entries to return (default 20)
            offset : int - skip first N entries (default 0)
        """
        from flask import request

        limit = request.args.get('limit', 20, type=int)
        offset = request.args.get('offset', 0, type=int)

        # Return newest first
        ordered = list(reversed(_verify_history))
        page = ordered[offset:offset + limit]

        return {
            'ok': True,
            'total': len(_verify_history),
            'offset': offset,
            'limit': limit,
            'runs': page,
        }

    @app.route('/api/verdent/subagents', methods=['GET'])
    async def verdent_list_subagents():
        """List available Verdent subagents with their descriptions and capabilities."""
        agents = []
        for key, info in SUBAGENTS.items():
            agents.append({
                'key': key,
                'name': info['name'],
                'description': info['description'],
                'capabilities': info['capabilities'],
            })
        return {'ok': True, 'subagents': agents}

    @app.route('/api/verdent/subagents/invoke', methods=['POST'])
    async def verdent_invoke_subagent():
        """
        Invoke a Verdent subagent.

        Request body (JSON):
            agent  : "verifier" | "explorer" | "code-reviewer"
            prompt : str - natural language instruction for the subagent
            scope  : str - optional scope override ("full" | "changed" | "module")
            module_path : str - required when scope == "module"

        Returns a structured response describing what the subagent would do.
        Since the actual Verdent MCP server may not be running, this endpoint
        returns a simulated response that describes the actions the subagent
        would take.
        """
        from flask import request

        body = request.get_json(silent=True) or {}
        agent_key = body.get('agent', '').lower()
        prompt = body.get('prompt', '')
        scope = body.get('scope', _verdent_config['default_scope'])
        module_path = body.get('module_path')

        if agent_key not in SUBAGENTS:
            return {
                'ok': False,
                'error': f'Unknown subagent: {agent_key}',
                'valid_agents': list(SUBAGENTS.keys()),
            }, 400

        if not prompt:
            return {'ok': False, 'error': 'Missing required field: prompt'}, 400

        agent_info = SUBAGENTS[agent_key]

        # Build a simulated response based on the subagent type
        if agent_key == 'verifier':
            # The Verifier would run tools and check correctness
            try:
                target = _resolve_target(scope, module_path)
            except ValueError as ve:
                return {'ok': False, 'error': str(ve)}, 400

            response = {
                'agent': agent_info['name'],
                'action': 'verify',
                'scope': scope,
                'target': target[:200],
                'plan': [
                    'Resolve target files based on scope',
                    'Run configured verification tools sequentially',
                    'Capture exit codes and parse structured output',
                    'Determine pass/fail for each tool',
                    'If any tool fails, emit fix-request payload',
                    'Aggregate results into a VerifyResult',
                ],
                'prompt_received': prompt[:500],
                'note': (
                    'This is a simulated response. When the Verdent MCP server '
                    'is available, this endpoint will delegate to the real '
                    '@Verifier subagent for live correctness checking.'
                ),
            }

        elif agent_key == 'explorer':
            # The Explorer would scan the repo
            response = {
                'agent': agent_info['name'],
                'action': 'explore',
                'scope': scope,
                'project_root': str(PROJECT_ROOT),
                'plan': [
                    'Walk the project directory tree',
                    'Classify files by language (Python, Rust, JS, config, etc.)',
                    'Detect test directories and config files',
                    'If scope is "changed", run git diff to find modified files',
                    'Return a scoped file manifest for the Verifier',
                ],
                'prompt_received': prompt[:500],
                'note': (
                    'This is a simulated response. When the Verdent MCP server '
                    'is available, this endpoint will delegate to the real '
                    '@Explorer subagent for live repository discovery.'
                ),
            }

        elif agent_key == 'code-reviewer':
            # The Code-reviewer would analyze diffs
            response = {
                'agent': agent_info['name'],
                'action': 'review',
                'scope': scope,
                'plan': [
                    'Fetch recent diffs (git diff HEAD or specified range)',
                    'Analyze changed lines for complexity and style issues',
                    'Check naming conventions and consistency',
                    'Flag potential architecture or dependency concerns',
                    'Produce a structured review with severity ratings',
                ],
                'prompt_received': prompt[:500],
                'note': (
                    'This is a simulated response. When the Verdent MCP server '
                    'is available, this endpoint will delegate to the real '
                    '@Code-reviewer subagent for live quality analysis.'
                ),
            }
        else:
            response = {'error': 'Unhandled agent'}

        return {
            'ok': True,
            'invocation': {
                'agent': agent_key,
                'prompt': prompt[:500],
                'scope': scope,
            },
            'response': response,
        }

    @app.route('/api/verdent/config', methods=['GET'])
    async def verdent_get_config():
        """Return the current Verdent integration configuration."""
        return {
            'ok': True,
            'config': _verdent_config,
            'available_tools': list(VERIFY_TOOLS.keys()),
            'available_scopes': ['full', 'changed', 'module'],
        }

    @app.route('/api/verdent/config', methods=['POST'])
    async def verdent_update_config():
        """
        Update Verdent integration configuration.

        Request body (JSON) - all fields optional:
            default_scope          : "full" | "changed" | "module"
            default_tools          : list of tool keys
            max_retries            : int (0-10)
            tool_timeout_seconds   : int (5-300)
            auto_fix               : bool
            parallel               : bool
            stop_on_first_failure  : bool
        """
        from flask import request

        body = request.get_json(silent=True) or {}

        allowed_scopes = ('full', 'changed', 'module')
        errors = []

        if 'default_scope' in body:
            if body['default_scope'] not in allowed_scopes:
                errors.append(f'default_scope must be one of {allowed_scopes}')
            else:
                _verdent_config['default_scope'] = body['default_scope']

        if 'default_tools' in body:
            tools = body['default_tools']
            if not isinstance(tools, list):
                errors.append('default_tools must be a list')
            else:
                invalid = [t for t in tools if t not in VERIFY_TOOLS]
                if invalid:
                    errors.append(f'Unknown tools in default_tools: {invalid}')
                else:
                    _verdent_config['default_tools'] = tools

        if 'max_retries' in body:
            val = body['max_retries']
            if not isinstance(val, int) or val < 0 or val > 10:
                errors.append('max_retries must be an integer between 0 and 10')
            else:
                _verdent_config['max_retries'] = val

        if 'tool_timeout_seconds' in body:
            val = body['tool_timeout_seconds']
            if not isinstance(val, int) or val < 5 or val > 300:
                errors.append('tool_timeout_seconds must be an integer between 5 and 300')
            else:
                _verdent_config['tool_timeout_seconds'] = val

        if 'auto_fix' in body:
            _verdent_config['auto_fix'] = bool(body['auto_fix'])

        if 'parallel' in body:
            _verdent_config['parallel'] = bool(body['parallel'])

        if 'stop_on_first_failure' in body:
            _verdent_config['stop_on_first_failure'] = bool(body['stop_on_first_failure'])

        if errors:
            return {
                'ok': False,
                'errors': errors,
                'config': _verdent_config,
            }, 400

        return {
            'ok': True,
            'config': _verdent_config,
        }

    logger.info("Verdent AI verify loop API routes registered")

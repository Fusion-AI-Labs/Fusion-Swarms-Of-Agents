"""
Google Antigravity Integration -- Mission Control, artifacts, terminal
policy, browser extension, skills, review policy, security hardening,
web search, deep research, URL summarization, and codebase exploration.

Provides HTTP endpoints for managing Gemini CLI / Antigravity sessions,
mission control, artifact tracking, terminal execution policies,
browser allowlists, skill packs, review policy, hardening profiles,
Google Custom Search, multi-source research, and codebase exploration.

Web search / research requires environment variables (or runtime config):
  GOOGLE_API_KEY            - Google API key (Custom Search, etc.)
  GOOGLE_CSE_ID             - Google Custom Search Engine ID
  ANTIGRAVITY_TIMEOUT       - HTTP timeout in seconds (default 15)
  ANTIGRAVITY_MAX_HISTORY   - Max research history entries to keep (default 200)
"""

import requests as http_requests
import os
import json
import hashlib
import logging
import time
import uuid
import subprocess as _subprocess
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from html.parser import HTMLParser

logger = logging.getLogger("FusionAntigravityAPI")

# ---------------------------------------------------------------------------
# Project paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# ---------------------------------------------------------------------------
# Mission Control in-memory storage (would be persisted in production)
# ---------------------------------------------------------------------------
_missions: Dict[str, Dict[str, Any]] = {}
_artifacts: Dict[str, Dict[str, Any]] = {}

_terminal_policy: Dict[str, Any] = {
    "mode": "request-review",
    "allowed_modes": ["auto-execute", "request-review"],
    "auto_approve_patterns": ["ls", "cat", "echo", "pwd"],
    "deny_patterns": ["rm -rf /", "mkfs", "dd if="],
    "updated_at": time.time(),
}

_browser_allowlist: List[str] = [
    "https://docs.google.com/*",
    "https://github.com/*",
    "https://stackoverflow.com/*",
]

_skill_packs: List[Dict[str, Any]] = [
    {
        "id": "sp-web-research",
        "name": "Web Research",
        "description": "Search, browse, and summarize web pages",
        "installed": True,
        "version": "1.2.0",
    },
    {
        "id": "sp-code-review",
        "name": "Code Review",
        "description": "Automated code review and suggestion generation",
        "installed": True,
        "version": "1.0.3",
    },
]

_review_policy: Dict[str, Any] = {
    "mode": "auto",
    "allowed_modes": ["auto", "manual", "threshold"],
    "confidence_threshold": 0.85,
    "require_human_for": ["file_delete", "deploy", "credential_access"],
    "updated_at": time.time(),
}

_hardening: Dict[str, Any] = {
    "status": "partial",
    "packs_applied": ["basic-sandbox"],
    "available_packs": [
        "basic-sandbox",
        "network-isolation",
        "read-only-fs",
        "credential-vault",
        "audit-logging",
    ],
    "updated_at": time.time(),
}

# ---------------------------------------------------------------------------
# Google Search / Research configuration
# ---------------------------------------------------------------------------
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY', '')
GOOGLE_CSE_ID = os.getenv('GOOGLE_CSE_ID', '')
ANTIGRAVITY_TIMEOUT = int(os.getenv('ANTIGRAVITY_TIMEOUT', '15'))
ANTIGRAVITY_MAX_HISTORY = int(os.getenv('ANTIGRAVITY_MAX_HISTORY', '200'))

GOOGLE_SEARCH_URL = 'https://www.googleapis.com/customsearch/v1'

_research_history: List[Dict[str, Any]] = []

_antigravity_config: Dict[str, Any] = {
    'google_api_key_set': bool(GOOGLE_API_KEY),
    'google_cse_id_set': bool(GOOGLE_CSE_ID),
    'timeout_seconds': ANTIGRAVITY_TIMEOUT,
    'max_history': ANTIGRAVITY_MAX_HISTORY,
    'default_num_results': 10,
    'default_research_depth': 'shallow',
    'url_fetch_max_bytes': 512_000,
    'codebase_root': str(PROJECT_ROOT),
}


# ---------------------------------------------------------------------------
# Research / Exploration helpers
# ---------------------------------------------------------------------------

def _now_iso() -> str:
    """Return current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()


def _record_history(entry_type: str, query: str, result_summary: str,
                    details: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Append a research/exploration event to in-memory history."""
    entry = {
        'id': hashlib.sha256(
            f'{entry_type}:{query}:{_now_iso()}'.encode()
        ).hexdigest()[:12],
        'type': entry_type,
        'query': query[:500],
        'result_summary': result_summary[:1000],
        'details': details or {},
        'timestamp': _now_iso(),
    }
    _research_history.append(entry)
    while len(_research_history) > _antigravity_config['max_history']:
        _research_history.pop(0)
    return entry


class _HTMLTextExtractor(HTMLParser):
    """Minimal HTML-to-text extractor for URL summarization."""

    def __init__(self):
        super().__init__()
        self._pieces: List[str] = []
        self._skip = False
        self._skip_tags = {'script', 'style', 'noscript', 'svg', 'head'}

    def handle_starttag(self, tag, attrs):
        if tag.lower() in self._skip_tags:
            self._skip = True

    def handle_endtag(self, tag):
        if tag.lower() in self._skip_tags:
            self._skip = False

    def handle_data(self, data):
        if not self._skip:
            text = data.strip()
            if text:
                self._pieces.append(text)

    def get_text(self) -> str:
        return ' '.join(self._pieces)


def _html_to_text(html: str) -> str:
    """Extract readable text from an HTML document."""
    extractor = _HTMLTextExtractor()
    try:
        extractor.feed(html)
        return extractor.get_text()
    except Exception:
        return re.sub(r'<[^>]+>', ' ', html)


def _google_search(query: str, num_results: int = 10,
                   start: int = 1) -> Dict[str, Any]:
    """Execute a Google Custom Search API request."""
    if not GOOGLE_API_KEY:
        return {'error': 'GOOGLE_API_KEY is not configured'}
    if not GOOGLE_CSE_ID:
        return {'error': 'GOOGLE_CSE_ID is not configured'}

    params = {
        'key': GOOGLE_API_KEY,
        'cx': GOOGLE_CSE_ID,
        'q': query,
        'num': min(num_results, 10),
        'start': start,
    }

    try:
        resp = http_requests.get(
            GOOGLE_SEARCH_URL,
            params=params,
            timeout=_antigravity_config['timeout_seconds'],
        )
        if resp.status_code == 200:
            return resp.json()
        elif resp.status_code == 403:
            return {
                'error': 'Google API returned 403 -- check API key and quotas',
                'status_code': resp.status_code,
                'body': resp.text[:500],
            }
        else:
            return {
                'error': f'Google API returned HTTP {resp.status_code}',
                'status_code': resp.status_code,
                'body': resp.text[:500],
            }
    except http_requests.ConnectionError:
        return {'error': 'Cannot reach Google Custom Search API'}
    except http_requests.Timeout:
        return {'error': f'Google API timed out after {_antigravity_config["timeout_seconds"]}s'}
    except Exception as exc:
        return {'error': str(exc)}


def _fetch_url(url: str, max_bytes: Optional[int] = None) -> Dict[str, Any]:
    """Fetch a URL and return its content."""
    max_bytes = max_bytes or _antigravity_config['url_fetch_max_bytes']
    try:
        resp = http_requests.get(
            url,
            timeout=_antigravity_config['timeout_seconds'],
            headers={
                'User-Agent': 'FusionSwarms-Antigravity/1.0',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            },
            stream=True,
        )
        content = resp.raw.read(max_bytes).decode('utf-8', errors='replace')
        content_type = resp.headers.get('Content-Type', 'unknown')

        return {
            'url': url,
            'status_code': resp.status_code,
            'content_type': content_type,
            'content': content,
            'length': len(content),
            'truncated': len(content) >= max_bytes,
        }
    except http_requests.ConnectionError:
        return {'url': url, 'error': 'Connection failed'}
    except http_requests.Timeout:
        return {'url': url, 'error': f'Timed out after {_antigravity_config["timeout_seconds"]}s'}
    except Exception as exc:
        return {'url': url, 'error': str(exc)}


def _explore_directory(base_path: Path, query: str,
                       max_files: int = 200) -> Dict[str, Any]:
    """Walk a directory tree and find files matching a query pattern."""
    if not base_path.exists():
        return {'error': f'Path does not exist: {base_path}'}
    if not base_path.is_dir():
        return {'error': f'Not a directory: {base_path}'}

    resolved = base_path.resolve()
    if not str(resolved).startswith(str(PROJECT_ROOT.resolve())):
        return {'error': 'Path must be inside the project root'}

    results: List[Dict[str, Any]] = []
    query_lower = query.lower()
    skip_dirs = {'.git', 'node_modules', '__pycache__', 'target', '.next',
                 'dist', 'build', '.mypy_cache', '.pytest_cache', 'venv',
                 '.venv', '.tox', 'egg-info'}

    count = 0
    for item in sorted(resolved.rglob('*')):
        parts = item.relative_to(resolved).parts
        if any(p in skip_dirs or p.startswith('.') for p in parts):
            continue
        if not item.is_file():
            continue

        name_lower = item.name.lower()
        rel_path = str(item.relative_to(resolved))

        matched = False
        if query_lower in name_lower:
            matched = True
        elif query_lower in rel_path.lower():
            matched = True
        elif query_lower.startswith('.') and item.suffix.lower() == query_lower:
            matched = True
        elif query_lower in (item.suffix.lstrip('.').lower()):
            matched = True

        if matched:
            try:
                stat = item.stat()
                results.append({
                    'path': rel_path,
                    'name': item.name,
                    'extension': item.suffix,
                    'size_bytes': stat.st_size,
                    'modified': datetime.fromtimestamp(
                        stat.st_mtime, tz=timezone.utc
                    ).isoformat(),
                })
            except OSError:
                results.append({
                    'path': rel_path,
                    'name': item.name,
                    'extension': item.suffix,
                    'size_bytes': -1,
                    'modified': None,
                })

            count += 1
            if count >= max_files:
                break

    return {
        'base_path': str(resolved.relative_to(PROJECT_ROOT)),
        'query': query,
        'total_matches': len(results),
        'truncated': count >= max_files,
        'files': results,
    }


def _grep_codebase(query: str, path: Path,
                   max_matches: int = 100) -> Dict[str, Any]:
    """Search file contents using grep/ripgrep for a pattern."""
    resolved = path.resolve()
    if not str(resolved).startswith(str(PROJECT_ROOT.resolve())):
        return {'error': 'Path must be inside the project root'}

    matches: List[Dict[str, Any]] = []

    for tool in ['rg', 'grep']:
        try:
            cmd = [tool]
            if tool == 'rg':
                cmd.extend([
                    '--no-heading', '--line-number', '--color', 'never',
                    '--max-count', '5',
                    '--max-filesize', '1M',
                    '-g', '!.git', '-g', '!node_modules', '-g', '!target',
                    '-g', '!__pycache__',
                    query, str(resolved),
                ])
            else:
                cmd.extend([
                    '-rn', '--include=*.py', '--include=*.rs',
                    '--include=*.ts', '--include=*.tsx', '--include=*.js',
                    '--include=*.json', '--include=*.toml', '--include=*.yaml',
                    '--include=*.yml', '--include=*.html', '--include=*.css',
                    query, str(resolved),
                ])

            proc = _subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=15,
                cwd=str(PROJECT_ROOT),
            )

            for line in proc.stdout.splitlines()[:max_matches]:
                parts = line.split(':', 2)
                if len(parts) >= 3:
                    file_path = parts[0]
                    try:
                        line_no = int(parts[1])
                    except ValueError:
                        line_no = 0
                    content = parts[2].strip()[:200]

                    try:
                        rel = str(Path(file_path).relative_to(PROJECT_ROOT))
                    except ValueError:
                        rel = file_path

                    matches.append({
                        'file': rel,
                        'line': line_no,
                        'content': content,
                    })

            return {
                'query': query,
                'tool_used': tool,
                'total_matches': len(matches),
                'matches': matches,
            }

        except FileNotFoundError:
            continue
        except _subprocess.TimeoutExpired:
            return {'error': 'Search timed out after 15s', 'query': query}
        except Exception as exc:
            logger.warning("Grep with %s failed: %s", tool, exc)
            continue

    return {
        'error': 'Neither rg nor grep is available on this system',
        'query': query,
    }


# ---------------------------------------------------------------------------
# Route registration
# ---------------------------------------------------------------------------

def register_antigravity_routes(app):
    """Register Antigravity / Gemini CLI API routes and Google research routes."""

    # ===================================================================
    # Mission Control / Gemini CLI routes (original)
    # ===================================================================

    @app.route("/api/antigravity/status", methods=["GET"])
    async def antigravity_status():
        """Check Antigravity / Gemini CLI availability and Google API health."""
        import shutil
        import subprocess

        cli_path = shutil.which("gemini")
        available = cli_path is not None
        version = None
        if available:
            try:
                result = subprocess.run(
                    [cli_path, "--version"],
                    capture_output=True, text=True, timeout=10,
                )
                version = result.stdout.strip() or result.stderr.strip()
            except Exception as exc:
                version = f"error: {exc}"

        # Also check Google API status
        api_reachable = False
        api_error = None
        if GOOGLE_API_KEY and GOOGLE_CSE_ID:
            try:
                resp = http_requests.get(
                    GOOGLE_SEARCH_URL,
                    params={
                        'key': GOOGLE_API_KEY,
                        'cx': GOOGLE_CSE_ID,
                        'q': 'test',
                        'num': 1,
                    },
                    timeout=min(_antigravity_config['timeout_seconds'], 10),
                )
                api_reachable = resp.status_code == 200
                if not api_reachable:
                    api_error = f'HTTP {resp.status_code}'
            except http_requests.ConnectionError:
                api_error = 'Connection failed'
            except http_requests.Timeout:
                api_error = 'Connection timed out'
            except Exception as exc:
                api_error = str(exc)

        return {
            "available": available,
            "cli_path": cli_path,
            "version": version,
            "active_missions": len([m for m in _missions.values() if m["status"] == "active"]),
            "hardening_status": _hardening["status"],
            "google_api_key_set": bool(GOOGLE_API_KEY),
            "google_cse_id_set": bool(GOOGLE_CSE_ID),
            "api_reachable": api_reachable,
            "api_error": api_error,
            "project_root": str(PROJECT_ROOT),
            "history_count": len(_research_history),
            "checked_at": _now_iso(),
        }

    @app.route("/api/antigravity/missions", methods=["GET"])
    async def antigravity_missions_list():
        """List active missions (agent work sessions)."""
        from flask import request

        status_filter = request.args.get("status")
        missions = list(_missions.values())
        if status_filter:
            missions = [m for m in missions if m["status"] == status_filter]
        missions.sort(key=lambda m: m.get("created_at", 0), reverse=True)
        return {"missions": missions, "count": len(missions)}

    @app.route("/api/antigravity/missions", methods=["POST"])
    async def antigravity_missions_create():
        """Create a new mission."""
        from flask import request

        data = request.json if hasattr(request, "json") else {}
        name = data.get("name")
        if not name:
            return {"error": "Missing 'name' field"}, 400
        mission_id = f"mission-{str(uuid.uuid4())[:8]}"
        now = time.time()
        mission = {
            "id": mission_id,
            "name": name,
            "description": data.get("description", ""),
            "status": "active",
            "model": data.get("model", "gemini-2.5-pro"),
            "goal": data.get("goal", ""),
            "steps_completed": 0,
            "steps_total": data.get("steps_total", 0),
            "artifacts": [],
            "created_at": now,
            "updated_at": now,
        }
        _missions[mission_id] = mission
        return {"status": "created", "mission": mission}, 201

    @app.route("/api/antigravity/missions/<mission_id>", methods=["GET"])
    async def antigravity_missions_detail(mission_id: str):
        """Get mission details."""
        mission = _missions.get(mission_id)
        if not mission:
            return {"error": f"Mission '{mission_id}' not found"}, 404
        attached = []
        for aid in mission.get("artifacts", []):
            art = _artifacts.get(aid)
            if art:
                attached.append(art)
        return {"mission": mission, "artifacts": attached}

    @app.route("/api/antigravity/artifacts", methods=["GET"])
    async def antigravity_artifacts_list():
        """List artifacts (plans, diagrams, images, code diffs)."""
        from flask import request

        kind = request.args.get("type")
        arts = list(_artifacts.values())
        if kind:
            arts = [a for a in arts if a.get("type") == kind]
        arts.sort(key=lambda a: a.get("created_at", 0), reverse=True)
        return {"artifacts": arts, "count": len(arts)}

    @app.route("/api/antigravity/artifacts/<artifact_id>", methods=["GET"])
    async def antigravity_artifacts_detail(artifact_id: str):
        """Get specific artifact."""
        art = _artifacts.get(artifact_id)
        if not art:
            return {"error": f"Artifact '{artifact_id}' not found"}, 404
        return {"artifact": art}

    @app.route("/api/antigravity/terminal-policy", methods=["GET"])
    async def antigravity_terminal_policy_get():
        """Get terminal execution policy."""
        return {"terminal_policy": _terminal_policy}

    @app.route("/api/antigravity/terminal-policy", methods=["POST"])
    async def antigravity_terminal_policy_set():
        """Set terminal execution policy (auto-execute / request-review)."""
        from flask import request

        data = request.json if hasattr(request, "json") else {}
        mode = data.get("mode")
        if mode:
            if mode not in _terminal_policy["allowed_modes"]:
                return {
                    "error": f"Invalid mode '{mode}'",
                    "allowed": _terminal_policy["allowed_modes"],
                }, 400
            _terminal_policy["mode"] = mode
        if "auto_approve_patterns" in data:
            _terminal_policy["auto_approve_patterns"] = list(data["auto_approve_patterns"])
        if "deny_patterns" in data:
            _terminal_policy["deny_patterns"] = list(data["deny_patterns"])
        _terminal_policy["updated_at"] = time.time()
        return {"status": "updated", "terminal_policy": _terminal_policy}

    @app.route("/api/antigravity/browser-allowlist", methods=["GET"])
    async def antigravity_browser_allowlist_get():
        """Get browser URL allowlist."""
        return {"allowlist": _browser_allowlist, "count": len(_browser_allowlist)}

    @app.route("/api/antigravity/browser-allowlist", methods=["POST"])
    async def antigravity_browser_allowlist_set():
        """Update browser URL allowlist."""
        from flask import request

        data = request.json if hasattr(request, "json") else {}
        action = data.get("action", "replace")
        urls = data.get("urls")
        if urls is None:
            return {"error": "Missing 'urls' field"}, 400
        if action == "replace":
            _browser_allowlist.clear()
            _browser_allowlist.extend(urls)
        elif action == "add":
            for url in urls:
                if url not in _browser_allowlist:
                    _browser_allowlist.append(url)
        elif action == "remove":
            for url in urls:
                if url in _browser_allowlist:
                    _browser_allowlist.remove(url)
        else:
            return {"error": f"Invalid action '{action}', use replace/add/remove"}, 400
        return {"status": "updated", "allowlist": _browser_allowlist, "count": len(_browser_allowlist)}

    @app.route("/api/antigravity/skills", methods=["GET"])
    async def antigravity_skills_list():
        """List skill packs."""
        return {"skills": _skill_packs, "count": len(_skill_packs)}

    @app.route("/api/antigravity/skills/install", methods=["POST"])
    async def antigravity_skills_install():
        """Install a skill pack."""
        from flask import request

        data = request.json if hasattr(request, "json") else {}
        name = data.get("name")
        if not name:
            return {"error": "Missing 'name' field"}, 400
        for sp in _skill_packs:
            if sp["name"].lower() == name.lower():
                if sp["installed"]:
                    return {"status": "already_installed", "skill": sp}
                sp["installed"] = True
                sp["version"] = data.get("version", sp.get("version", "1.0.0"))
                return {"status": "installed", "skill": sp}
        new_sp = {
            "id": f"sp-{str(uuid.uuid4())[:8]}",
            "name": name,
            "description": data.get("description", ""),
            "installed": True,
            "version": data.get("version", "1.0.0"),
        }
        _skill_packs.append(new_sp)
        return {"status": "installed", "skill": new_sp}, 201

    @app.route("/api/antigravity/review-policy", methods=["GET"])
    async def antigravity_review_policy_get():
        """Get review policy."""
        return {"review_policy": _review_policy}

    @app.route("/api/antigravity/review-policy", methods=["POST"])
    async def antigravity_review_policy_set():
        """Set review policy."""
        from flask import request

        data = request.json if hasattr(request, "json") else {}
        mode = data.get("mode")
        if mode:
            if mode not in _review_policy["allowed_modes"]:
                return {
                    "error": f"Invalid mode '{mode}'",
                    "allowed": _review_policy["allowed_modes"],
                }, 400
            _review_policy["mode"] = mode
        if "confidence_threshold" in data:
            val = float(data["confidence_threshold"])
            if not (0.0 <= val <= 1.0):
                return {"error": "confidence_threshold must be between 0.0 and 1.0"}, 400
            _review_policy["confidence_threshold"] = val
        if "require_human_for" in data:
            _review_policy["require_human_for"] = list(data["require_human_for"])
        _review_policy["updated_at"] = time.time()
        return {"status": "updated", "review_policy": _review_policy}

    @app.route("/api/antigravity/models", methods=["GET"])
    async def antigravity_models_list():
        """List available Gemini models."""
        import shutil
        import subprocess

        cli_path = shutil.which("gemini")
        if not cli_path:
            return {
                "models": [
                    {"name": "gemini-2.5-pro", "tier": "pro"},
                    {"name": "gemini-2.5-flash", "tier": "flash"},
                    {"name": "gemini-3-pro-preview", "tier": "pro"},
                ],
                "source": "defaults",
            }
        try:
            result = subprocess.run(
                [cli_path, "--list-models"],
                capture_output=True, text=True, timeout=15,
            )
            lines = [l.strip() for l in result.stdout.strip().splitlines() if l.strip()]
            models = [{"name": l} for l in lines]
            return {"models": models, "source": "cli"}
        except Exception as exc:
            return {"error": f"Failed to list models: {exc}"}, 500

    @app.route("/api/antigravity/execute", methods=["POST"])
    async def antigravity_execute():
        """Run an Antigravity command via gemini CLI."""
        from flask import request
        import shutil
        import subprocess

        data = request.json if hasattr(request, "json") else {}
        prompt = data.get("prompt")
        if not prompt:
            return {"error": "Missing 'prompt' field"}, 400
        cli_path = shutil.which("gemini")
        if not cli_path:
            return {"error": "Gemini CLI not found on PATH"}, 503
        model = data.get("model")
        cmd = [cli_path, "-o", "json"]
        if model:
            cmd.extend(["--model", model])
        cmd.append(prompt)
        started_at = time.time()
        try:
            result = subprocess.run(
                cmd,
                capture_output=True, text=True,
                timeout=data.get("timeout", 120),
                cwd=data.get("cwd"),
            )
            return {
                "status": "completed" if result.returncode == 0 else "failed",
                "exit_code": result.returncode,
                "stdout": result.stdout[:10000],
                "stderr": result.stderr[:2000],
                "duration_seconds": round(time.time() - started_at, 2),
            }
        except subprocess.TimeoutExpired:
            return {"error": "Command timed out", "duration_seconds": round(time.time() - started_at, 2)}, 504
        except Exception as exc:
            return {"error": f"Execution failed: {exc}"}, 500

    @app.route("/api/antigravity/hardening", methods=["GET"])
    async def antigravity_hardening_get():
        """Get security hardening status."""
        return {"hardening": _hardening}

    @app.route("/api/antigravity/hardening", methods=["POST"])
    async def antigravity_hardening_apply():
        """Apply a hardening pack."""
        from flask import request

        data = request.json if hasattr(request, "json") else {}
        pack_name = data.get("pack")
        if not pack_name:
            return {"error": "Missing 'pack' field"}, 400
        if pack_name not in _hardening["available_packs"]:
            return {
                "error": f"Unknown pack '{pack_name}'",
                "available": _hardening["available_packs"],
            }, 400
        if pack_name in _hardening["packs_applied"]:
            return {"status": "already_applied", "hardening": _hardening}
        _hardening["packs_applied"].append(pack_name)
        if len(_hardening["packs_applied"]) == len(_hardening["available_packs"]):
            _hardening["status"] = "full"
        else:
            _hardening["status"] = "partial"
        _hardening["updated_at"] = time.time()
        return {"status": "applied", "pack": pack_name, "hardening": _hardening}

    # ===================================================================
    # Google Search / Research / Exploration routes (from antigravity_integration.py)
    # ===================================================================

    @app.route('/api/antigravity/search', methods=['POST'])
    async def antigravity_web_search():
        """
        Perform a web search via Google Custom Search API.

        Body: {
            "query": "...",
            "num_results": 10,
            "start": 1
        }
        """
        from flask import request

        body = request.get_json(silent=True) or {}
        query = body.get('query', '').strip()
        num_results = body.get('num_results', _antigravity_config['default_num_results'])
        start = body.get('start', 1)

        if not query:
            return {'ok': False, 'error': 'Missing required field: query'}, 400

        num_results = max(1, min(int(num_results), 10))
        start = max(1, int(start))

        raw = _google_search(query, num_results=num_results, start=start)

        if 'error' in raw:
            _record_history('search', query, f'Error: {raw["error"]}')
            return {
                'ok': False,
                'error': raw['error'],
                'query': query,
                'fallback': True,
                'hint': (
                    'Configure GOOGLE_API_KEY and GOOGLE_CSE_ID environment '
                    'variables, or update via POST /api/antigravity/config.'
                ),
            }

        items = raw.get('items', [])
        search_info = raw.get('searchInformation', {})

        results = []
        for item in items:
            results.append({
                'title': item.get('title', ''),
                'link': item.get('link', ''),
                'snippet': item.get('snippet', ''),
                'display_link': item.get('displayLink', ''),
                'mime': item.get('mime'),
                'image': item.get('pagemap', {}).get('cse_image', [{}])[0].get('src')
                if item.get('pagemap', {}).get('cse_image') else None,
            })

        _record_history('search', query, f'{len(results)} results found', {
            'num_results': len(results),
            'total_results': search_info.get('totalResults'),
        })

        return {
            'ok': True,
            'query': query,
            'total_results': search_info.get('totalResults', '0'),
            'search_time': search_info.get('searchTime', 0),
            'count': len(results),
            'start': start,
            'results': results,
        }

    @app.route('/api/antigravity/research', methods=['POST'])
    async def antigravity_research_topic():
        """
        Deep research on a topic using multi-source aggregation.

        Body: {
            "topic": "...",
            "depth": "shallow" | "deep",
            "sources": ["web", "codebase"],
            "max_results": 10
        }
        """
        from flask import request

        body = request.get_json(silent=True) or {}
        topic = body.get('topic', '').strip()
        depth = body.get('depth', _antigravity_config['default_research_depth'])
        sources = body.get('sources', ['web'])
        max_results = body.get('max_results', 10)

        if not topic:
            return {'ok': False, 'error': 'Missing required field: topic'}, 400
        if depth not in ('shallow', 'deep'):
            return {'ok': False, 'error': 'depth must be "shallow" or "deep"'}, 400
        if not isinstance(sources, list):
            return {'ok': False, 'error': 'sources must be a list'}, 400

        max_results = max(1, min(int(max_results), 30))
        research_start = datetime.now(timezone.utc)
        findings: Dict[str, Any] = {
            'topic': topic, 'depth': depth, 'sources_used': [],
            'web_results': [], 'codebase_results': [], 'related_queries': [],
        }

        if 'web' in sources and GOOGLE_API_KEY and GOOGLE_CSE_ID:
            findings['sources_used'].append('web')
            primary = _google_search(topic, num_results=min(max_results, 10))
            if 'error' not in primary:
                for item in primary.get('items', []):
                    findings['web_results'].append({
                        'title': item.get('title', ''),
                        'link': item.get('link', ''),
                        'snippet': item.get('snippet', ''),
                    })
                if depth == 'deep' and len(findings['web_results']) > 0:
                    related_terms = set()
                    for r in findings['web_results'][:5]:
                        snippet = r.get('snippet', '')
                        for match in re.findall(r'"([^"]+)"', snippet):
                            if len(match) > 3 and match.lower() != topic.lower():
                                related_terms.add(match)
                    related_queries = [
                        f'{topic} tutorial',
                        f'{topic} best practices',
                        f'{topic} examples',
                    ]
                    related_queries.extend(list(related_terms)[:3])
                    findings['related_queries'] = related_queries[:5]
                    for rq in findings['related_queries'][:2]:
                        extra = _google_search(rq, num_results=5)
                        if 'error' not in extra:
                            for item in extra.get('items', []):
                                link = item.get('link', '')
                                if not any(r['link'] == link for r in findings['web_results']):
                                    findings['web_results'].append({
                                        'title': item.get('title', ''),
                                        'link': link,
                                        'snippet': item.get('snippet', ''),
                                        'from_query': rq,
                                    })
            else:
                findings['web_error'] = primary['error']
        elif 'web' in sources:
            findings['web_error'] = 'Google API not configured'

        if 'codebase' in sources:
            findings['sources_used'].append('codebase')
            grep_result = _grep_codebase(topic, PROJECT_ROOT, max_matches=50)
            if 'error' not in grep_result:
                findings['codebase_results'] = grep_result.get('matches', [])
            else:
                findings['codebase_error'] = grep_result['error']

        duration_ms = int(
            (datetime.now(timezone.utc) - research_start).total_seconds() * 1000
        )
        findings['duration_ms'] = duration_ms
        findings['total_web_results'] = len(findings['web_results'])
        findings['total_codebase_results'] = len(findings['codebase_results'])

        _record_history('research', topic,
                        f'{depth} research: {findings["total_web_results"]} web, '
                        f'{findings["total_codebase_results"]} codebase results',
                        {'depth': depth, 'sources': sources, 'duration_ms': duration_ms})

        return {'ok': True, **findings}

    @app.route('/api/antigravity/summarize', methods=['POST'])
    async def antigravity_summarize_url():
        """Fetch and summarize a URL."""
        from flask import request

        body = request.get_json(silent=True) or {}
        url = body.get('url', '').strip()
        prompt = body.get('prompt', '').strip()
        max_length = body.get('max_length', 2000)

        if not url:
            return {'ok': False, 'error': 'Missing required field: url'}, 400
        if not url.startswith(('http://', 'https://')):
            return {'ok': False, 'error': 'URL must start with http:// or https://'}, 400

        max_length = max(100, min(int(max_length), 50000))
        fetch_result = _fetch_url(url)

        if 'error' in fetch_result:
            _record_history('summarize', url, f'Fetch error: {fetch_result["error"]}')
            return {'ok': False, 'error': fetch_result['error'], 'url': url}

        content = fetch_result.get('content', '')
        content_type = fetch_result.get('content_type', '')

        if 'html' in content_type.lower():
            text = _html_to_text(content)
        else:
            text = content

        truncated = len(text) > max_length
        text = text[:max_length]

        title = ''
        if 'html' in content_type.lower():
            title_match = re.search(r'<title[^>]*>(.*?)</title>', content, re.IGNORECASE | re.DOTALL)
            if title_match:
                title = title_match.group(1).strip()

        paragraphs = [p.strip() for p in text.split('\n') if len(p.strip()) > 50]
        summary = paragraphs[0] if paragraphs else text[:500]

        relevant_sections: List[str] = []
        if prompt:
            prompt_words = set(prompt.lower().split())
            for para in paragraphs:
                para_words = set(para.lower().split())
                overlap = len(prompt_words & para_words)
                if overlap >= 2:
                    relevant_sections.append(para[:300])
                if len(relevant_sections) >= 5:
                    break

        _record_history('summarize', url,
                        f'Fetched {fetch_result.get("length", 0)} bytes, '
                        f'extracted {len(text)} chars of text',
                        {'title': title, 'prompt': prompt[:200] if prompt else None})

        return {
            'ok': True, 'url': url, 'title': title,
            'content_type': content_type,
            'status_code': fetch_result.get('status_code'),
            'raw_length': fetch_result.get('length', 0),
            'text_length': len(text), 'text_truncated': truncated,
            'summary': summary,
            'relevant_sections': relevant_sections if prompt else [],
            'full_text': text,
            'prompt': prompt if prompt else None,
        }

    @app.route('/api/antigravity/explore', methods=['POST'])
    async def antigravity_explore_codebase():
        """Explore codebase structure and patterns."""
        from flask import request

        body = request.get_json(silent=True) or {}
        query = body.get('query', '').strip()
        scope = body.get('scope', 'full')
        rel_path = body.get('path', '').strip()
        mode = body.get('mode', 'both')
        max_results = body.get('max_results', 100)

        if not query:
            return {'ok': False, 'error': 'Missing required field: query'}, 400
        if scope not in ('full', 'directory'):
            return {'ok': False, 'error': 'scope must be "full" or "directory"'}, 400
        if mode not in ('files', 'grep', 'both'):
            return {'ok': False, 'error': 'mode must be "files", "grep", or "both"'}, 400

        max_results = max(1, min(int(max_results), 500))

        if scope == 'directory' and rel_path:
            base_path = (PROJECT_ROOT / rel_path).resolve()
            if not str(base_path).startswith(str(PROJECT_ROOT.resolve())):
                return {'ok': False, 'error': 'path must be inside the project root'}, 400
            if not base_path.exists():
                return {'ok': False, 'error': f'Path does not exist: {rel_path}'}, 404
        else:
            base_path = PROJECT_ROOT

        explore_start = datetime.now(timezone.utc)
        results: Dict[str, Any] = {
            'query': query, 'scope': scope,
            'base_path': str(base_path.relative_to(PROJECT_ROOT)) if base_path != PROJECT_ROOT else '.',
            'file_matches': [], 'content_matches': [],
        }

        if mode in ('files', 'both'):
            dir_result = _explore_directory(base_path, query, max_files=max_results)
            if 'error' not in dir_result:
                results['file_matches'] = dir_result.get('files', [])
                results['file_matches_total'] = dir_result.get('total_matches', 0)
                results['file_search_truncated'] = dir_result.get('truncated', False)
            else:
                results['file_search_error'] = dir_result['error']

        if mode in ('grep', 'both'):
            grep_result = _grep_codebase(query, base_path, max_matches=max_results)
            if 'error' not in grep_result:
                results['content_matches'] = grep_result.get('matches', [])
                results['content_matches_total'] = grep_result.get('total_matches', 0)
                results['grep_tool'] = grep_result.get('tool_used')
            else:
                results['content_search_error'] = grep_result['error']

        duration_ms = int(
            (datetime.now(timezone.utc) - explore_start).total_seconds() * 1000
        )
        results['duration_ms'] = duration_ms

        _record_history('explore', query,
                        f'{len(results.get("file_matches", []))} files, '
                        f'{len(results.get("content_matches", []))} content matches',
                        {'scope': scope, 'mode': mode, 'duration_ms': duration_ms})

        return {'ok': True, **results}

    @app.route('/api/antigravity/history', methods=['GET'])
    async def antigravity_get_history():
        """Get research/exploration history."""
        from flask import request

        type_filter = request.args.get('type', '').strip()
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)
        limit = max(1, min(limit, 500))
        offset = max(0, offset)

        ordered = list(reversed(_research_history))
        if type_filter:
            ordered = [e for e in ordered if e.get('type') == type_filter]

        total = len(ordered)
        page = ordered[offset:offset + limit]

        return {
            'ok': True, 'total': total,
            'offset': offset, 'limit': limit,
            'entries': page,
        }

    @app.route('/api/antigravity/config', methods=['GET'])
    async def antigravity_get_config():
        """Return Antigravity integration config (no secrets exposed)."""
        return {
            'ok': True,
            'config': {
                'google_api_key_set': bool(GOOGLE_API_KEY),
                'google_cse_id_set': bool(GOOGLE_CSE_ID),
                'timeout_seconds': _antigravity_config['timeout_seconds'],
                'max_history': _antigravity_config['max_history'],
                'default_num_results': _antigravity_config['default_num_results'],
                'default_research_depth': _antigravity_config['default_research_depth'],
                'url_fetch_max_bytes': _antigravity_config['url_fetch_max_bytes'],
                'codebase_root': _antigravity_config['codebase_root'],
                'history_count': len(_research_history),
            },
        }

    @app.route('/api/antigravity/config', methods=['POST'])
    async def antigravity_update_config():
        """Update Antigravity integration config at runtime."""
        from flask import request

        global GOOGLE_API_KEY, GOOGLE_CSE_ID

        body = request.get_json(silent=True) or {}
        updated: List[str] = []
        errors: List[str] = []

        if 'google_api_key' in body:
            GOOGLE_API_KEY = str(body['google_api_key'])
            _antigravity_config['google_api_key_set'] = bool(GOOGLE_API_KEY)
            updated.append('google_api_key')

        if 'google_cse_id' in body:
            GOOGLE_CSE_ID = str(body['google_cse_id'])
            _antigravity_config['google_cse_id_set'] = bool(GOOGLE_CSE_ID)
            updated.append('google_cse_id')

        if 'timeout_seconds' in body:
            val = body['timeout_seconds']
            if isinstance(val, (int, float)) and 1 <= val <= 120:
                _antigravity_config['timeout_seconds'] = int(val)
                updated.append('timeout_seconds')
            else:
                errors.append('timeout_seconds must be an integer between 1 and 120')

        if 'max_history' in body:
            val = body['max_history']
            if isinstance(val, int) and 10 <= val <= 10000:
                _antigravity_config['max_history'] = val
                updated.append('max_history')
            else:
                errors.append('max_history must be an integer between 10 and 10000')

        if 'default_num_results' in body:
            val = body['default_num_results']
            if isinstance(val, int) and 1 <= val <= 10:
                _antigravity_config['default_num_results'] = val
                updated.append('default_num_results')
            else:
                errors.append('default_num_results must be an integer between 1 and 10')

        if 'default_research_depth' in body:
            val = body['default_research_depth']
            if val in ('shallow', 'deep'):
                _antigravity_config['default_research_depth'] = val
                updated.append('default_research_depth')
            else:
                errors.append('default_research_depth must be "shallow" or "deep"')

        if 'url_fetch_max_bytes' in body:
            val = body['url_fetch_max_bytes']
            if isinstance(val, int) and 1000 <= val <= 10_000_000:
                _antigravity_config['url_fetch_max_bytes'] = val
                updated.append('url_fetch_max_bytes')
            else:
                errors.append('url_fetch_max_bytes must be an integer between 1000 and 10000000')

        if 'codebase_root' in body:
            val = body['codebase_root']
            candidate = Path(val).resolve()
            if candidate.is_dir():
                _antigravity_config['codebase_root'] = str(candidate)
                updated.append('codebase_root')
            else:
                errors.append(f'codebase_root path does not exist: {val}')

        if errors and not updated:
            return {'ok': False, 'errors': errors}, 400
        if not updated and not errors:
            return {'ok': True, 'message': 'No recognised config fields provided'}

        logger.info("Antigravity config updated: %s", ', '.join(updated))

        response: Dict[str, Any] = {
            'ok': True,
            'message': 'Config updated (runtime only, not persisted)',
            'updated_fields': updated,
        }
        if errors:
            response['errors'] = errors
        return response

    logger.info("Antigravity / Gemini CLI API routes registered (with Google research)")

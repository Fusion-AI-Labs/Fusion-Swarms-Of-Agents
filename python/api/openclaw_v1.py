"""
Clawdbot/OpenClaw Multi-Channel Messaging Integration
Bridges Fusion Swarms dashboard <-> OpenClaw multi-channel messaging gateway.

OpenClaw provides:
  - Multi-channel inbox: WhatsApp, Telegram, Slack, Discord, Google Chat,
    Signal, iMessage, BlueBubbles, Teams, Matrix, Zalo, WebChat
  - Multiple isolated agents (each with own workspace/identity)
  - Agent runtime with bootstrap files (AGENTS.md, SOUL.md, TOOLS.md, etc.)
  - Routing rules for DMs, groups, and channel rooms
  - Node system for companion devices

Configuration is persisted to a JSON file at the project root so state
survives restarts without requiring a database.
"""

import subprocess
import os
import json
import uuid
import shutil
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("FusionOpenClaw")

PROJECT_ROOT = Path(__file__).parent.parent.parent
CONFIG_FILE = PROJECT_ROOT / 'openclaw_config.json'

SUPPORTED_CHANNELS = [
    'whatsapp', 'telegram', 'slack', 'discord', 'google_chat',
    'signal', 'imessage', 'bluebubbles', 'teams', 'matrix',
    'zalo', 'webchat',
]

# Bootstrap file names recognised by the OpenClaw agent runtime
AGENT_BOOTSTRAP_FILES = [
    'AGENTS.md', 'SOUL.md', 'TOOLS.md', 'RULES.md', 'CONTEXT.md',
]

# CLI binary name (overridable via environment)
OPENCLAW_CLI = os.getenv('OPENCLAW_CLI', 'openclaw')

# Default timeout for subprocess calls (seconds)
CLI_TIMEOUT = int(os.getenv('OPENCLAW_CLI_TIMEOUT', '15'))


# ---------------------------------------------------------------------------
# Persistent config helpers
# ---------------------------------------------------------------------------

def _default_config() -> Dict[str, Any]:
    """Return a clean default configuration dict."""
    return {
        'openclaw_url': os.getenv('OPENCLAW_URL', 'http://127.0.0.1:3200'),
        'api_token': os.getenv('OPENCLAW_API_TOKEN', ''),
        'auto_connect': False,
        'default_agent': None,
        'log_messages': True,
        'max_message_log': 500,
    }


def _load_config() -> Dict[str, Any]:
    """Load persisted config from disk, falling back to defaults."""
    defaults = _default_config()
    if CONFIG_FILE.is_file():
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as fh:
                stored = json.load(fh)
            # Merge: stored values override defaults
            defaults.update(stored)
        except (json.JSONDecodeError, OSError) as exc:
            logger.warning("Failed to read %s: %s", CONFIG_FILE, exc)
    return defaults


def _save_config(cfg: Dict[str, Any]) -> None:
    """Persist config to the JSON file."""
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as fh:
            json.dump(cfg, fh, indent=2)
    except OSError as exc:
        logger.error("Failed to write %s: %s", CONFIG_FILE, exc)


# ---------------------------------------------------------------------------
# In-memory state
# ---------------------------------------------------------------------------

_agents: Dict[str, Dict[str, Any]] = {}
_routing_rules: List[Dict[str, Any]] = []
_nodes: Dict[str, Dict[str, Any]] = {}
_message_log: List[Dict[str, Any]] = []
_channel_configs: Dict[str, Dict[str, Any]] = {}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _now_iso() -> str:
    """Return current UTC time as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()


def _cli_available() -> bool:
    """Check whether the OpenClaw CLI binary is on PATH."""
    return shutil.which(OPENCLAW_CLI) is not None


def _run_cli(*args: str, timeout: int = CLI_TIMEOUT) -> Dict[str, Any]:
    """
    Run an OpenClaw CLI command and return structured output.

    Returns a dict with keys: ok, stdout, stderr, exit_code.
    Gracefully handles the CLI not being installed.
    """
    if not _cli_available():
        return {
            'ok': False,
            'stdout': '',
            'stderr': f'{OPENCLAW_CLI} is not installed or not on PATH',
            'exit_code': -1,
        }

    cmd = [OPENCLAW_CLI] + list(args)
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(PROJECT_ROOT),
        )
        return {
            'ok': proc.returncode == 0,
            'stdout': proc.stdout[:8000] if proc.stdout else '',
            'stderr': proc.stderr[:4000] if proc.stderr else '',
            'exit_code': proc.returncode,
        }
    except subprocess.TimeoutExpired:
        return {
            'ok': False,
            'stdout': '',
            'stderr': f'CLI timed out after {timeout}s',
            'exit_code': -1,
        }
    except FileNotFoundError:
        return {
            'ok': False,
            'stdout': '',
            'stderr': f'{OPENCLAW_CLI} not found',
            'exit_code': -1,
        }
    except Exception as exc:
        return {
            'ok': False,
            'stdout': '',
            'stderr': str(exc)[:2000],
            'exit_code': -1,
        }


def _try_cli_json(*args: str) -> Optional[Any]:
    """
    Run the CLI expecting JSON output.  Returns the parsed object on success,
    or None on any failure.
    """
    result = _run_cli(*args)
    if result['ok'] and result['stdout']:
        try:
            return json.loads(result['stdout'])
        except json.JSONDecodeError:
            pass
    return None


# ---------------------------------------------------------------------------
# Route registration
# ---------------------------------------------------------------------------

def register_openclaw_routes(app):
    """Register OpenClaw multi-channel messaging API routes."""

    # -----------------------------------------------------------------------
    # Status
    # -----------------------------------------------------------------------

    @app.route('/api/openclaw/status', methods=['GET'])
    async def openclaw_status():
        """Check OpenClaw gateway status and connected channels."""
        cfg = _load_config()
        cli_installed = _cli_available()

        # Try to get live status from CLI
        live_status = None
        connected_channels: List[str] = []
        if cli_installed:
            live_status = _try_cli_json('status', '--json')
            if live_status and isinstance(live_status, dict):
                connected_channels = live_status.get('connected_channels', [])

        # Fall back to channels that have config entries
        if not connected_channels:
            connected_channels = [
                ch for ch, cc in _channel_configs.items()
                if cc.get('enabled', False)
            ]

        return {
            'ok': True,
            'service': 'openclaw-messaging-gateway',
            'version': '1.0.0',
            'cli_installed': cli_installed,
            'cli_binary': OPENCLAW_CLI,
            'openclaw_url': cfg.get('openclaw_url'),
            'connected_channels': connected_channels,
            'total_agents': len(_agents),
            'total_nodes': len(_nodes),
            'total_routing_rules': len(_routing_rules),
            'message_log_size': len(_message_log),
            'supported_channels': SUPPORTED_CHANNELS,
            'live_status': live_status,
            'checked_at': _now_iso(),
        }

    # -----------------------------------------------------------------------
    # Channels
    # -----------------------------------------------------------------------

    @app.route('/api/openclaw/channels', methods=['GET'])
    async def openclaw_list_channels():
        """List all supported and connected channels."""
        channels = []
        for ch in SUPPORTED_CHANNELS:
            cc = _channel_configs.get(ch, {})
            channels.append({
                'channel': ch,
                'enabled': cc.get('enabled', False),
                'configured': bool(cc),
                'config_keys': list(cc.keys()) if cc else [],
            })

        return {
            'ok': True,
            'supported_channels': SUPPORTED_CHANNELS,
            'channels': channels,
        }

    @app.route('/api/openclaw/channels/<channel>/config', methods=['GET'])
    async def openclaw_get_channel_config(channel: str):
        """Get configuration for a specific channel."""
        channel = channel.lower()
        if channel not in SUPPORTED_CHANNELS:
            return {
                'ok': False,
                'error': f'Unsupported channel: {channel}',
                'supported': SUPPORTED_CHANNELS,
            }, 400

        cc = _channel_configs.get(channel, {})

        # Mask sensitive fields (tokens, secrets, passwords)
        safe_config = {}
        for key, val in cc.items():
            if any(s in key.lower() for s in ('token', 'secret', 'password', 'key', 'credential')):
                safe_config[key] = '***' if val else ''
            else:
                safe_config[key] = val

        return {
            'ok': True,
            'channel': channel,
            'config': safe_config,
        }

    @app.route('/api/openclaw/channels/<channel>/config', methods=['POST'])
    async def openclaw_update_channel_config(channel: str):
        """
        Update configuration for a specific channel.

        Request body (JSON): arbitrary key-value pairs for the channel config.
        At minimum, include {"enabled": true} to activate the channel.
        """
        from flask import request

        channel = channel.lower()
        if channel not in SUPPORTED_CHANNELS:
            return {
                'ok': False,
                'error': f'Unsupported channel: {channel}',
                'supported': SUPPORTED_CHANNELS,
            }, 400

        body = request.get_json(silent=True) or {}
        if not body:
            return {'ok': False, 'error': 'Request body is empty'}, 400

        existing = _channel_configs.get(channel, {})
        existing.update(body)
        existing['updated_at'] = _now_iso()
        _channel_configs[channel] = existing

        # Persist channel configs alongside main config
        cfg = _load_config()
        cfg['channel_configs'] = _channel_configs
        _save_config(cfg)

        # Try to apply via CLI if available
        cli_result = None
        if _cli_available():
            cli_result = _run_cli(
                'channel', 'configure', channel,
                '--json', json.dumps(body),
            )

        return {
            'ok': True,
            'channel': channel,
            'config': existing,
            'cli_applied': cli_result['ok'] if cli_result else None,
            'cli_output': cli_result['stderr'] if cli_result and not cli_result['ok'] else None,
        }

    # -----------------------------------------------------------------------
    # Agents
    # -----------------------------------------------------------------------

    @app.route('/api/openclaw/agents', methods=['GET'])
    async def openclaw_list_agents():
        """List all OpenClaw agents."""
        # Try CLI first for live data
        live_agents = _try_cli_json('agent', 'list', '--json')

        if live_agents and isinstance(live_agents, list):
            return {
                'ok': True,
                'source': 'cli',
                'agents': live_agents,
                'count': len(live_agents),
            }

        # Fall back to in-memory store
        agents_list = list(_agents.values())
        return {
            'ok': True,
            'source': 'local',
            'agents': agents_list,
            'count': len(agents_list),
        }

    @app.route('/api/openclaw/agents', methods=['POST'])
    async def openclaw_create_agent():
        """
        Create a new OpenClaw agent.

        Request body (JSON):
            {
                "name": "support-bot",
                "identity": "Friendly support assistant",
                "channels": ["telegram", "slack"],
                "bootstrap": {
                    "SOUL.md": "You are a helpful support agent...",
                    "TOOLS.md": "Available tools: ..."
                }
            }
        """
        from flask import request

        body = request.get_json(silent=True) or {}
        name = body.get('name', '').strip()
        identity = body.get('identity', '')
        channels = body.get('channels', [])
        bootstrap = body.get('bootstrap', {})

        if not name:
            return {'ok': False, 'error': 'Missing required field: name'}, 400

        # Validate channel names
        invalid_channels = [c for c in channels if c.lower() not in SUPPORTED_CHANNELS]
        if invalid_channels:
            return {
                'ok': False,
                'error': f'Unsupported channel(s): {", ".join(invalid_channels)}',
                'supported': SUPPORTED_CHANNELS,
            }, 400

        # Validate bootstrap file names
        invalid_files = [f for f in bootstrap.keys() if f not in AGENT_BOOTSTRAP_FILES]
        if invalid_files:
            return {
                'ok': False,
                'error': f'Unrecognised bootstrap file(s): {", ".join(invalid_files)}',
                'valid_files': AGENT_BOOTSTRAP_FILES,
            }, 400

        agent_id = str(uuid.uuid4())
        agent = {
            'id': agent_id,
            'name': name,
            'identity': identity,
            'channels': [c.lower() for c in channels],
            'bootstrap': bootstrap,
            'status': 'created',
            'created_at': _now_iso(),
            'updated_at': _now_iso(),
        }

        # Try to create via CLI
        cli_result = None
        if _cli_available():
            cli_args = ['agent', 'create', '--name', name]
            if identity:
                cli_args.extend(['--identity', identity])
            for ch in channels:
                cli_args.extend(['--channel', ch.lower()])
            cli_result = _run_cli(*cli_args)

            if cli_result['ok']:
                agent['status'] = 'active'
                # Try to extract CLI-assigned ID from output
                try:
                    cli_data = json.loads(cli_result['stdout'])
                    if isinstance(cli_data, dict) and 'id' in cli_data:
                        agent_id = cli_data['id']
                        agent['id'] = agent_id
                except (json.JSONDecodeError, KeyError):
                    pass

        _agents[agent_id] = agent

        logger.info("Created agent %s (%s)", agent_id, name)

        return {
            'ok': True,
            'agent': agent,
            'cli_applied': cli_result['ok'] if cli_result else None,
        }, 201

    @app.route('/api/openclaw/agents/<agent_id>', methods=['GET'])
    async def openclaw_get_agent(agent_id: str):
        """Get agent details including workspace and identity."""
        # Try CLI first
        live_agent = _try_cli_json('agent', 'info', agent_id, '--json')
        if live_agent and isinstance(live_agent, dict):
            return {
                'ok': True,
                'source': 'cli',
                'agent': live_agent,
            }

        # Fall back to local store
        agent = _agents.get(agent_id)
        if not agent:
            return {
                'ok': False,
                'error': f'Agent {agent_id} not found',
            }, 404

        return {
            'ok': True,
            'source': 'local',
            'agent': agent,
        }

    @app.route('/api/openclaw/agents/<agent_id>', methods=['DELETE'])
    async def openclaw_delete_agent(agent_id: str):
        """Delete an OpenClaw agent."""
        agent = _agents.get(agent_id)
        if not agent:
            return {
                'ok': False,
                'error': f'Agent {agent_id} not found',
            }, 404

        # Try CLI
        cli_result = None
        if _cli_available():
            cli_result = _run_cli('agent', 'delete', agent_id)

        # Remove any routing rules referencing this agent
        global _routing_rules
        _routing_rules = [r for r in _routing_rules if r.get('agent') != agent_id]

        del _agents[agent_id]

        logger.info("Deleted agent %s (%s)", agent_id, agent.get('name'))

        return {
            'ok': True,
            'message': f'Agent {agent_id} deleted',
            'cli_applied': cli_result['ok'] if cli_result else None,
        }

    @app.route('/api/openclaw/agents/<agent_id>/identity', methods=['POST'])
    async def openclaw_set_agent_identity(agent_id: str):
        """
        Set agent identity (SOUL.md, AGENTS.md, etc.).

        Request body (JSON):
            {
                "SOUL.md": "You are a helpful assistant...",
                "AGENTS.md": "## Agent definition ...",
                "TOOLS.md": "Available tools: ..."
            }

        Only recognised bootstrap file names are accepted.
        """
        from flask import request

        agent = _agents.get(agent_id)
        if not agent:
            return {
                'ok': False,
                'error': f'Agent {agent_id} not found',
            }, 404

        body = request.get_json(silent=True) or {}
        if not body:
            return {'ok': False, 'error': 'Request body is empty'}, 400

        invalid_files = [f for f in body.keys() if f not in AGENT_BOOTSTRAP_FILES]
        if invalid_files:
            return {
                'ok': False,
                'error': f'Unrecognised bootstrap file(s): {", ".join(invalid_files)}',
                'valid_files': AGENT_BOOTSTRAP_FILES,
            }, 400

        # Merge bootstrap files
        existing_bootstrap = agent.get('bootstrap', {})
        existing_bootstrap.update(body)
        agent['bootstrap'] = existing_bootstrap
        agent['updated_at'] = _now_iso()

        # Try to push identity files via CLI
        cli_result = None
        if _cli_available():
            cli_result = _run_cli(
                'agent', 'set-identity', agent_id,
                '--json', json.dumps(body),
            )

        return {
            'ok': True,
            'agent_id': agent_id,
            'bootstrap_files': list(existing_bootstrap.keys()),
            'cli_applied': cli_result['ok'] if cli_result else None,
        }

    # -----------------------------------------------------------------------
    # Routing
    # -----------------------------------------------------------------------

    @app.route('/api/openclaw/routing', methods=['GET'])
    async def openclaw_get_routing_rules():
        """Get message routing rules."""
        # Try CLI
        live_rules = _try_cli_json('routing', 'list', '--json')
        if live_rules and isinstance(live_rules, list):
            return {
                'ok': True,
                'source': 'cli',
                'rules': live_rules,
                'count': len(live_rules),
            }

        return {
            'ok': True,
            'source': 'local',
            'rules': _routing_rules,
            'count': len(_routing_rules),
        }

    @app.route('/api/openclaw/routing', methods=['POST'])
    async def openclaw_update_routing_rules():
        """
        Update message routing rules.

        Request body (JSON):
            {
                "rules": [
                    {
                        "channel": "telegram",
                        "type": "dm",
                        "agent": "<agent_id>",
                        "priority": 1,
                        "filter": "optional regex or keyword filter"
                    },
                    {
                        "channel": "slack",
                        "type": "group",
                        "agent": "<agent_id>",
                        "priority": 2
                    }
                ]
            }

        Replaces the entire routing table.
        Valid types: "dm", "group", "room".
        """
        from flask import request

        global _routing_rules

        body = request.get_json(silent=True) or {}
        rules = body.get('rules')

        if rules is None or not isinstance(rules, list):
            return {
                'ok': False,
                'error': 'Missing or invalid field: rules (must be a list)',
            }, 400

        valid_types = ('dm', 'group', 'room')
        errors: List[str] = []

        for idx, rule in enumerate(rules):
            if not isinstance(rule, dict):
                errors.append(f'Rule at index {idx} must be an object')
                continue
            if rule.get('channel', '').lower() not in SUPPORTED_CHANNELS:
                errors.append(
                    f'Rule {idx}: unsupported channel "{rule.get("channel")}"'
                )
            if rule.get('type', '') not in valid_types:
                errors.append(
                    f'Rule {idx}: type must be one of {valid_types}, '
                    f'got "{rule.get("type")}"'
                )
            if not rule.get('agent'):
                errors.append(f'Rule {idx}: missing required field "agent"')

        if errors:
            return {'ok': False, 'errors': errors}, 400

        # Normalise and store
        normalised: List[Dict[str, Any]] = []
        for idx, rule in enumerate(rules):
            normalised.append({
                'id': rule.get('id', str(uuid.uuid4())),
                'channel': rule['channel'].lower(),
                'type': rule['type'],
                'agent': rule['agent'],
                'priority': rule.get('priority', idx),
                'filter': rule.get('filter'),
                'created_at': _now_iso(),
            })

        _routing_rules = normalised

        # Persist
        cfg = _load_config()
        cfg['routing_rules'] = _routing_rules
        _save_config(cfg)

        # Try CLI
        cli_result = None
        if _cli_available():
            cli_result = _run_cli(
                'routing', 'set',
                '--json', json.dumps(normalised),
            )

        logger.info("Updated routing rules: %d rule(s)", len(normalised))

        return {
            'ok': True,
            'rules': normalised,
            'count': len(normalised),
            'cli_applied': cli_result['ok'] if cli_result else None,
        }

    # -----------------------------------------------------------------------
    # Nodes (companion devices)
    # -----------------------------------------------------------------------

    @app.route('/api/openclaw/nodes', methods=['GET'])
    async def openclaw_list_nodes():
        """List connected companion nodes."""
        # Try CLI
        live_nodes = _try_cli_json('node', 'list', '--json')
        if live_nodes and isinstance(live_nodes, list):
            return {
                'ok': True,
                'source': 'cli',
                'nodes': live_nodes,
                'count': len(live_nodes),
            }

        nodes_list = list(_nodes.values())
        return {
            'ok': True,
            'source': 'local',
            'nodes': nodes_list,
            'count': len(nodes_list),
        }

    # -----------------------------------------------------------------------
    # Messages
    # -----------------------------------------------------------------------

    @app.route('/api/openclaw/messages/recent', methods=['GET'])
    async def openclaw_recent_messages():
        """
        Get recent messages across all channels.

        Query params:
            channel : str  - filter by channel name (optional)
            limit   : int  - max messages to return (default 50, max 500)
        """
        from flask import request

        channel_filter = request.args.get('channel', '').strip().lower()
        limit = min(int(request.args.get('limit', '50')), 500)

        # Try CLI for live message feed
        cli_args = ['messages', 'recent', '--limit', str(limit), '--json']
        if channel_filter:
            cli_args.extend(['--channel', channel_filter])
        live_messages = _try_cli_json(*cli_args)

        if live_messages and isinstance(live_messages, list):
            return {
                'ok': True,
                'source': 'cli',
                'messages': live_messages,
                'count': len(live_messages),
            }

        # Fall back to in-memory log (newest first)
        messages = list(reversed(_message_log))
        if channel_filter:
            messages = [m for m in messages if m.get('channel') == channel_filter]
        messages = messages[:limit]

        return {
            'ok': True,
            'source': 'local',
            'messages': messages,
            'count': len(messages),
        }

    # -----------------------------------------------------------------------
    # Config
    # -----------------------------------------------------------------------

    @app.route('/api/openclaw/config', methods=['GET'])
    async def openclaw_get_config():
        """Return OpenClaw integration config (secrets masked)."""
        cfg = _load_config()

        # Mask sensitive fields
        safe_cfg = {}
        for key, val in cfg.items():
            if any(s in key.lower() for s in ('token', 'secret', 'password', 'key', 'credential')):
                safe_cfg[key] = '***' if val else ''
            elif key == 'channel_configs':
                # Already handled separately
                safe_cfg[key] = {
                    ch: {
                        k: ('***' if any(s in k.lower() for s in ('token', 'secret', 'password', 'key')) and v else v)
                        for k, v in cc.items()
                    }
                    for ch, cc in (val or {}).items()
                }
            else:
                safe_cfg[key] = val

        return {
            'ok': True,
            'config': safe_cfg,
            'cli_installed': _cli_available(),
            'supported_channels': SUPPORTED_CHANNELS,
            'bootstrap_files': AGENT_BOOTSTRAP_FILES,
        }

    @app.route('/api/openclaw/config', methods=['POST'])
    async def openclaw_update_config():
        """
        Update OpenClaw integration config.

        Request body (JSON) -- all fields optional:
            {
                "openclaw_url": "http://127.0.0.1:3200",
                "api_token": "...",
                "auto_connect": true,
                "default_agent": "<agent_id>",
                "log_messages": true,
                "max_message_log": 500
            }

        Changes are persisted to openclaw_config.json.
        """
        from flask import request

        body = request.get_json(silent=True) or {}
        if not body:
            return {'ok': False, 'error': 'Request body is empty'}, 400

        cfg = _load_config()
        errors: List[str] = []

        if 'openclaw_url' in body:
            url = body['openclaw_url'].strip().rstrip('/')
            if not url.startswith(('http://', 'https://')):
                errors.append('openclaw_url must start with http:// or https://')
            else:
                cfg['openclaw_url'] = url

        if 'api_token' in body:
            cfg['api_token'] = body['api_token']

        if 'auto_connect' in body:
            cfg['auto_connect'] = bool(body['auto_connect'])

        if 'default_agent' in body:
            agent_id = body['default_agent']
            if agent_id is not None and agent_id not in _agents:
                errors.append(
                    f'default_agent "{agent_id}" does not exist; '
                    f'create the agent first or pass null to clear'
                )
            else:
                cfg['default_agent'] = agent_id

        if 'log_messages' in body:
            cfg['log_messages'] = bool(body['log_messages'])

        if 'max_message_log' in body:
            val = body['max_message_log']
            if not isinstance(val, int) or val < 0 or val > 10000:
                errors.append('max_message_log must be an integer between 0 and 10000')
            else:
                cfg['max_message_log'] = val

        if errors:
            return {'ok': False, 'errors': errors}, 400

        _save_config(cfg)

        logger.info("OpenClaw config updated")

        return {
            'ok': True,
            'message': 'Config updated and persisted',
            'config_file': str(CONFIG_FILE),
        }

    # -----------------------------------------------------------------------
    # Webhook receiver (messages inbound from OpenClaw)
    # -----------------------------------------------------------------------

    @app.route('/api/openclaw/webhook/inbound', methods=['POST'])
    async def openclaw_webhook_inbound():
        """
        Receive inbound messages from the OpenClaw gateway.

        Expected body:
            {
                "channel": "telegram",
                "sender": "user123",
                "message": "Hello!",
                "type": "dm|group|room",
                "agent_id": "...",
                "metadata": { ... }
            }

        This endpoint logs the message and can be extended to trigger
        downstream processing (e.g. routing to an agent, invoking a swarm).
        """
        from flask import request

        body = request.get_json(silent=True) or {}
        channel = body.get('channel', '').lower()
        sender = body.get('sender', 'unknown')
        message = body.get('message', '')
        msg_type = body.get('type', 'dm')
        agent_id = body.get('agent_id')
        metadata = body.get('metadata', {})

        if not channel:
            return {'ok': False, 'error': 'Missing required field: channel'}, 400
        if not message:
            return {'ok': False, 'error': 'Missing required field: message'}, 400

        cfg = _load_config()

        # Build message record
        record = {
            'id': str(uuid.uuid4()),
            'channel': channel,
            'sender': sender,
            'message': message[:4000],
            'type': msg_type,
            'agent_id': agent_id,
            'metadata': metadata,
            'received_at': _now_iso(),
        }

        # Auto-route to agent if not specified
        if not agent_id:
            for rule in sorted(_routing_rules, key=lambda r: r.get('priority', 999)):
                if rule['channel'] == channel and rule['type'] == msg_type:
                    record['agent_id'] = rule['agent']
                    record['routed_by_rule'] = rule['id']
                    break

        # Log message
        if cfg.get('log_messages', True):
            _message_log.append(record)
            max_log = cfg.get('max_message_log', 500)
            while len(_message_log) > max_log:
                _message_log.pop(0)

        logger.info(
            "Inbound message on %s from %s (type=%s, agent=%s)",
            channel, sender, msg_type, record.get('agent_id'),
        )

        return {
            'ok': True,
            'message_id': record['id'],
            'routed_to_agent': record.get('agent_id'),
        }, 202

    logger.info("OpenClaw multi-channel messaging API routes registered")

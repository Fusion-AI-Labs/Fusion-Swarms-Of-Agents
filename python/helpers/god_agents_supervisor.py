"""
GOD Agents Swarm Supervisor
Comprehensive supervision system for monitoring and managing GOD agents in Docker.
The main Fusion agent uses this to supervise its swarm of GOD agents.
"""

import asyncio
import time
import urllib.request
import urllib.error
import json
from typing import Dict, List, Optional, Set
from datetime import datetime, timedelta
from collections import defaultdict
from dataclasses import dataclass, field

from python.helpers.print_style import PrintStyle


@dataclass
class AgentStatus:
    """Status of a GOD agent in the swarm."""
    agent_id: str
    agent_name: str
    status: str  # 'active', 'idle', 'stuck', 'error', 'offline'
    last_activity: datetime
    last_tool_call: Optional[str] = None
    current_task: Optional[str] = None
    error_count: int = 0
    intervention_count: int = 0
    tasks_completed: int = 0
    uptime_seconds: int = 0

    def is_stuck(self, threshold_seconds: int = 60) -> bool:
        """Check if agent is stuck (no activity for threshold)."""
        if self.status == 'offline':
            return False
        idle_time = (datetime.now() - self.last_activity).total_seconds()
        return idle_time > threshold_seconds

    def is_healthy(self) -> bool:
        """Check if agent is healthy."""
        return (
            self.status in ['active', 'idle'] and
            self.error_count < 10 and
            not self.is_stuck()
        )


@dataclass
class SwarmMetrics:
    """Overall swarm health metrics."""
    total_agents: int = 0
    active_agents: int = 0
    idle_agents: int = 0
    stuck_agents: int = 0
    error_agents: int = 0
    offline_agents: int = 0
    total_tasks_completed: int = 0
    total_errors: int = 0
    total_interventions: int = 0
    avg_task_completion_time: float = 0.0
    swarm_health_score: float = 100.0  # 0-100

    def calculate_health_score(self, agents: List[AgentStatus]) -> float:
        """Calculate overall swarm health score."""
        if not agents:
            return 0.0

        healthy_count = sum(1 for a in agents if a.is_healthy())
        health_ratio = healthy_count / len(agents)

        # Penalize for errors and stuck agents
        error_penalty = min(self.total_errors * 2, 50)
        stuck_penalty = self.stuck_agents * 10

        score = (health_ratio * 100) - error_penalty - stuck_penalty
        return max(0.0, min(100.0, score))


class GODAgentsSwarmSupervisor:
    """
    Main supervisor for GOD agents swarm running in Docker.
    Monitors, intervenes, and coordinates multiple agents.
    """

    def __init__(self, api_base: str = "http://localhost:8080/api", api_key: Optional[str] = None):
        self.api_base = api_base
        self.api_key = api_key

        # Agent tracking
        self.agents: Dict[str, AgentStatus] = {}
        self.agent_tasks: Dict[str, List[str]] = defaultdict(list)

        # Metrics
        self.metrics = SwarmMetrics()

        # Configuration
        self.stuck_threshold = 60  # seconds
        self.check_interval = 30  # seconds
        self.auto_intervention_enabled = True
        self.auto_fix_enabled = True

        # Supervision state
        self.monitoring_task = None
        self.enabled = True
        self.last_health_check = None

        # Intervention tracking
        self.intervention_history = []
        self.auto_fix_history = []

        PrintStyle(font_color="cyan", bold=True).print("🎯 GOD Agents Swarm Supervisor Initialized")

    async def start(self):
        """Start the supervision system."""
        if self.monitoring_task is None:
            self.monitoring_task = asyncio.create_task(self._supervision_loop())
            PrintStyle(font_color="green", bold=True).print("✅ Swarm Supervision ACTIVE")

    async def stop(self):
        """Stop the supervision system."""
        self.enabled = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
            self.monitoring_task = None
            PrintStyle(font_color="yellow").print("⚠️  Swarm Supervision STOPPED")

    async def _supervision_loop(self):
        """Main supervision loop - monitors all GOD agents continuously."""
        PrintStyle(font_color="cyan").print("🔄 Starting continuous swarm monitoring...")

        while self.enabled:
            try:
                # 1. Discover and update agent list
                await self._discover_agents()

                # 2. Check health of each agent
                await self._check_all_agents_health()

                # 3. Detect stuck agents and intervene
                await self._detect_and_intervene_stuck()

                # 4. Monitor ongoing tasks
                await self._monitor_tasks()

                # 5. Auto-fix detected errors
                if self.auto_fix_enabled:
                    await self._auto_fix_errors()

                # 6. Update metrics
                self._update_metrics()

                # 7. Periodic reporting
                if self._should_report():
                    self._generate_health_report()

                await asyncio.sleep(self.check_interval)

            except asyncio.CancelledError:
                break
            except Exception as e:
                PrintStyle().error(f"❌ Supervision loop error: {e}")
                await asyncio.sleep(self.check_interval)

    def _http_get(self, path: str) -> Optional[Dict]:
        """Synchronous HTTP GET helper."""
        try:
            url = f"{self.api_base}{path}"
            req = urllib.request.Request(url)
            if self.api_key:
                req.add_header('Authorization', f'Bearer {self.api_key}')
            with urllib.request.urlopen(req, timeout=5) as resp:
                if resp.status == 200:
                    return json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 401:
                PrintStyle().error("GOD Agents API: Invalid authentication")
            else:
                PrintStyle().warning(f"GOD Agents API returned {e.code}")
        except (urllib.error.URLError, OSError):
            pass  # Connection refused / not available - silent
        except Exception as e:
            PrintStyle().error(f"HTTP GET error: {e}")
        return None

    def _http_post(self, path: str, data: Optional[Dict] = None) -> bool:
        """Synchronous HTTP POST helper."""
        try:
            url = f"{self.api_base}{path}"
            body = json.dumps(data).encode() if data else None
            req = urllib.request.Request(url, data=body, method='POST')
            req.add_header('Content-Type', 'application/json')
            if self.api_key:
                req.add_header('Authorization', f'Bearer {self.api_key}')
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status == 200
        except Exception:
            return False

    async def _discover_agents(self):
        """Discover all GOD agents in the swarm."""
        result = await asyncio.to_thread(self._http_get, "/agents")
        if result and isinstance(result, list):
            self._update_agent_list(result)

    def _update_agent_list(self, agents_data: List[Dict]):
        """Update internal agent tracking from API data."""
        current_time = datetime.now()

        for agent_data in agents_data:
            agent_id = agent_data.get('id')
            if not agent_id:
                continue

            if agent_id not in self.agents:
                # New agent discovered
                self.agents[agent_id] = AgentStatus(
                    agent_id=agent_id,
                    agent_name=agent_data.get('name', f'Agent-{agent_id[:8]}'),
                    status='active',
                    last_activity=current_time
                )
                PrintStyle(font_color="green").print(f"✨ New agent joined swarm: {self.agents[agent_id].agent_name}")
            else:
                # Update existing agent
                agent = self.agents[agent_id]
                agent.status = agent_data.get('status', 'unknown')
                agent.current_task = agent_data.get('current_task')

                # Update activity timestamp if agent is active
                if agent_data.get('last_activity'):
                    agent.last_activity = datetime.fromisoformat(agent_data['last_activity'])

    async def _check_all_agents_health(self):
        """Check health status of all agents."""
        self.last_health_check = datetime.now()

        for agent_id, agent in self.agents.items():
            # Check if agent is stuck
            if agent.is_stuck(self.stuck_threshold):
                if agent.status != 'stuck':
                    agent.status = 'stuck'
                    PrintStyle(font_color="yellow").print(
                        f"⚠️  Agent {agent.agent_name} is STUCK (idle {int((datetime.now() - agent.last_activity).total_seconds())}s)"
                    )

            # Check task progress
            if agent.current_task:
                task_status = await self._check_task_status(agent.current_task)
                if task_status and task_status.get('status') == 'failed':
                    agent.error_count += 1
                    agent.status = 'error'
                    PrintStyle().error(f"❌ Agent {agent.agent_name} task failed: {agent.current_task}")

    async def _detect_and_intervene_stuck(self):
        """Detect stuck agents and intervene."""
        if not self.auto_intervention_enabled:
            return

        for agent_id, agent in self.agents.items():
            if agent.status == 'stuck':
                await self._intervene_stuck_agent(agent)

    async def _intervene_stuck_agent(self, agent: AgentStatus):
        """Intervene when an agent is stuck."""
        idle_time = int((datetime.now() - agent.last_activity).total_seconds())

        PrintStyle(font_color="yellow", bold=True).print(
            f"🔧 INTERVENING: Agent {agent.agent_name} stuck for {idle_time}s"
        )

        intervention = {
            'agent_id': agent.agent_id,
            'agent_name': agent.agent_name,
            'time': datetime.now(),
            'idle_seconds': idle_time,
            'action': 'wake_up_command'
        }

        # Send intervention command
        success = await self._send_agent_command(
            agent.agent_id,
            {
                'type': 'intervention',
                'message': (
                    f"🔔 SUPERVISOR INTERVENTION (Idle: {idle_time}s)\n\n"
                    "You appear to be stuck. Please:\n"
                    "1. Report your current task status\n"
                    "2. If blocked, explain the blocker\n"
                    "3. If waiting for decision on obvious fix, execute it immediately\n"
                    "4. If truly stuck, request help or reassignment\n\n"
                    "Respond within 30 seconds or you will be restarted."
                )
            }
        )

        if success:
            agent.intervention_count += 1
            agent.last_activity = datetime.now()  # Reset idle timer
            intervention['success'] = True
            PrintStyle(font_color="green").print(f"✅ Intervention sent to {agent.agent_name}")
        else:
            intervention['success'] = False
            intervention['action'] = 'restart_agent'
            # If intervention fails, consider restarting the agent
            await self._restart_agent(agent)

        self.intervention_history.append(intervention)

    async def _send_agent_command(self, agent_id: str, command: Dict) -> bool:
        """Send a command to a specific agent."""
        return await asyncio.to_thread(
            self._http_post, f"/agents/{agent_id}/command", command
        )

    async def _restart_agent(self, agent: AgentStatus):
        """Restart a stuck/failed agent."""
        PrintStyle(font_color="red", bold=True).print(
            f"RESTARTING AGENT: {agent.agent_name} (too many failures/stuck too long)"
        )

        success = await asyncio.to_thread(
            self._http_post, f"/agents/{agent.agent_id}/restart"
        )
        if success:
            agent.status = 'active'
            agent.last_activity = datetime.now()
            agent.error_count = 0
            PrintStyle(font_color="green").print(f"Agent {agent.agent_name} restarted successfully")
        else:
            PrintStyle().error(f"Failed to restart agent {agent.agent_name}")

    async def _monitor_tasks(self):
        """Monitor ongoing tasks across all agents."""
        result = await asyncio.to_thread(self._http_get, "/tasks?status=in_progress")
        if result and isinstance(result, list):
            self._update_task_tracking(result)

    def _update_task_tracking(self, tasks: List[Dict]):
        """Update task tracking for all agents."""
        for task in tasks:
            task_id = task.get('id')
            assignee = task.get('assignee')

            if assignee and task_id:
                if task_id not in self.agent_tasks[assignee]:
                    self.agent_tasks[assignee].append(task_id)

    async def _check_task_status(self, task_id: str) -> Optional[Dict]:
        """Check status of a specific task."""
        return await asyncio.to_thread(self._http_get, f"/tasks/{task_id}")

    async def _auto_fix_errors(self):
        """Automatically fix common errors in agent work."""
        # Check for agents with recent errors
        for agent_id, agent in self.agents.items():
            if agent.error_count > 0 and agent.status == 'error':
                # Get recent task that failed
                if agent.current_task:
                    task_data = await self._check_task_status(agent.current_task)
                    if task_data:
                        error_info = task_data.get('error')
                        if error_info:
                            fix_applied = await self._attempt_auto_fix(agent, error_info)
                            if fix_applied:
                                self.auto_fix_history.append({
                                    'agent': agent.agent_name,
                                    'error': error_info,
                                    'time': datetime.now()
                                })

    async def _attempt_auto_fix(self, agent: AgentStatus, error_info: str) -> bool:
        """Attempt to automatically fix an error."""
        # Common error patterns and fixes
        if 'duplicate' in error_info.lower():
            PrintStyle(font_color="cyan").print(f"🔧 Auto-fixing duplicate error for {agent.agent_name}")
            return await self._send_agent_command(agent.agent_id, {
                'type': 'fix',
                'action': 'remove_duplicate',
                'error': error_info
            })

        elif 'missing' in error_info.lower() and 'dependency' in error_info.lower():
            PrintStyle(font_color="cyan").print(f"🔧 Auto-fixing missing dependency for {agent.agent_name}")
            return await self._send_agent_command(agent.agent_id, {
                'type': 'fix',
                'action': 'add_dependency',
                'error': error_info
            })

        return False

    def _update_metrics(self):
        """Update swarm metrics."""
        self.metrics.total_agents = len(self.agents)
        self.metrics.active_agents = sum(1 for a in self.agents.values() if a.status == 'active')
        self.metrics.idle_agents = sum(1 for a in self.agents.values() if a.status == 'idle')
        self.metrics.stuck_agents = sum(1 for a in self.agents.values() if a.status == 'stuck')
        self.metrics.error_agents = sum(1 for a in self.agents.values() if a.status == 'error')
        self.metrics.offline_agents = sum(1 for a in self.agents.values() if a.status == 'offline')

        self.metrics.total_tasks_completed = sum(a.tasks_completed for a in self.agents.values())
        self.metrics.total_errors = sum(a.error_count for a in self.agents.values())
        self.metrics.total_interventions = sum(a.intervention_count for a in self.agents.values())

        self.metrics.swarm_health_score = self.metrics.calculate_health_score(list(self.agents.values()))

    def _should_report(self) -> bool:
        """Check if it's time to generate a health report."""
        if not self.last_health_check:
            return True

        # Report every 60 seconds
        time_since_last = (datetime.now() - self.last_health_check).total_seconds()
        return time_since_last >= 60

    def _generate_health_report(self):
        """Generate and print swarm health report."""
        print("\n" + "="*70)
        PrintStyle(font_color="cyan", bold=True).print("📊 GOD AGENTS SWARM HEALTH REPORT")
        print("="*70)

        print(f"Total Agents:     {self.metrics.total_agents}")
        print(f"  ✅ Active:      {self.metrics.active_agents}")
        print(f"  💤 Idle:        {self.metrics.idle_agents}")
        print(f"  ⚠️  Stuck:       {self.metrics.stuck_agents}")
        print(f"  ❌ Error:       {self.metrics.error_agents}")
        print(f"  📴 Offline:     {self.metrics.offline_agents}")
        print()
        print(f"Tasks Completed:  {self.metrics.total_tasks_completed}")
        print(f"Total Errors:     {self.metrics.total_errors}")
        print(f"Interventions:    {self.metrics.total_interventions}")
        print(f"Auto-Fixes:       {len(self.auto_fix_history)}")
        print()

        # Health score with color coding
        score = self.metrics.swarm_health_score
        if score >= 80:
            color = "green"
            emoji = "🟢"
        elif score >= 50:
            color = "yellow"
            emoji = "🟡"
        else:
            color = "red"
            emoji = "🔴"

        PrintStyle(font_color=color, bold=True).print(f"{emoji} Swarm Health: {score:.1f}/100")
        print("="*70 + "\n")

    def get_status(self) -> Dict:
        """Get current supervision status."""
        return {
            'enabled': self.enabled,
            'total_agents': len(self.agents),
            'metrics': {
                'active': self.metrics.active_agents,
                'idle': self.metrics.idle_agents,
                'stuck': self.metrics.stuck_agents,
                'error': self.metrics.error_agents,
                'health_score': self.metrics.swarm_health_score
            },
            'recent_interventions': len(self.intervention_history),
            'recent_auto_fixes': len(self.auto_fix_history)
        }

    def get_agent_status(self, agent_id: str) -> Optional[Dict]:
        """Get status of a specific agent."""
        agent = self.agents.get(agent_id)
        if not agent:
            return None

        return {
            'id': agent.agent_id,
            'name': agent.agent_name,
            'status': agent.status,
            'last_activity': agent.last_activity.isoformat(),
            'idle_seconds': int((datetime.now() - agent.last_activity).total_seconds()),
            'current_task': agent.current_task,
            'error_count': agent.error_count,
            'interventions': agent.intervention_count,
            'tasks_completed': agent.tasks_completed,
            'is_healthy': agent.is_healthy()
        }

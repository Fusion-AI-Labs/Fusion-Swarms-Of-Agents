"""
Self-Supervision System for Fusion Swarm Agent
Enables the agent to monitor itself, detect errors, auto-fix obvious issues,
and intervene when stuck - similar to Claude's supervision behavior.
"""

import time
import asyncio
import re
from typing import Dict, List, Optional, Callable
from datetime import datetime
from pathlib import Path
import subprocess

from python.helpers.print_style import PrintStyle


class AutoFixSystem:
    """Automatically fix obvious compilation and runtime errors."""

    def __init__(self, agent):
        self.agent = agent
        self.fixes_applied = []
        self.fix_patterns = self._init_fix_patterns()

    def _init_fix_patterns(self) -> Dict[str, Callable]:
        """Initialize regex patterns and fix functions for common errors."""
        return {
            # Rust compilation errors
            'duplicate_module': {
                'pattern': r'the name `(\w+)` is defined multiple times.*?(\S+):(\d+):',
                'fix': self._fix_duplicate_module,
                'priority': 'high'
            },
            'missing_crate': {
                'pattern': r'unresolved import `(\w+)`.*?use of unresolved module or unlinked crate',
                'fix': self._fix_missing_crate,
                'priority': 'high'
            },
            'option_to_str': {
                'pattern': r'expected `&str`, found `Option<String>`',
                'fix': self._fix_option_to_str,
                'priority': 'medium'
            },
            'type_mismatch_result': {
                'pattern': r'expected `Result<.*?>`, found `(\w+)`',
                'fix': self._fix_wrap_in_result,
                'priority': 'medium'
            },
            # Python errors
            'syntax_error': {
                'pattern': r'SyntaxError: (.+)',
                'fix': self._fix_python_syntax,
                'priority': 'high'
            },
            'import_error': {
                'pattern': r'ModuleNotFoundError: No module named \'(\w+)\'',
                'fix': self._fix_python_import,
                'priority': 'high'
            },
        }

    def analyze_error(self, error_text: str) -> Optional[Dict]:
        """Analyze error and determine if auto-fix is possible."""
        for error_type, config in self.fix_patterns.items():
            match = re.search(config['pattern'], error_text, re.DOTALL)
            if match:
                return {
                    'type': error_type,
                    'match': match,
                    'fix_func': config['fix'],
                    'priority': config['priority'],
                    'original_error': error_text
                }
        return None

    def _fix_duplicate_module(self, match, context) -> bool:
        """Remove duplicate module definition."""
        module_name = match.group(1)
        file_path = match.group(2)
        line_num = int(match.group(3))

        try:
            # Remove the duplicate line
            with open(file_path, 'r') as f:
                lines = f.readlines()

            # Find and remove duplicate
            found_count = 0
            new_lines = []
            for i, line in enumerate(lines):
                if f'pub mod {module_name}' in line:
                    found_count += 1
                    if found_count > 1:  # Skip duplicate
                        continue
                new_lines.append(line)

            with open(file_path, 'w') as f:
                f.writelines(new_lines)

            self._log_fix(f"Removed duplicate module `{module_name}` from {file_path}")
            return True
        except Exception as e:
            PrintStyle().error(f"Auto-fix failed for duplicate module: {e}")
            return False

    def _fix_missing_crate(self, match, context) -> bool:
        """Add missing crate to Cargo.toml."""
        crate_name = match.group(1)

        # Common crate versions
        crate_versions = {
            'sha2': '0.10',
            'tokio': '1.0',
            'serde': '1.0',
            'serde_json': '1.0',
            'regex': '1.0',
        }

        version = crate_versions.get(crate_name, '1.0')

        try:
            cargo_path = Path(context.get('cargo_toml', 'Cargo.toml'))
            if not cargo_path.exists():
                return False

            with open(cargo_path, 'r') as f:
                content = f.read()

            # Add to dependencies section
            if '[dependencies]' in content:
                content = content.replace(
                    '[dependencies]',
                    f'[dependencies]\n{crate_name} = "{version}"'
                )
            else:
                content += f'\n\n[dependencies]\n{crate_name} = "{version}"\n'

            with open(cargo_path, 'w') as f:
                f.write(content)

            self._log_fix(f"Added `{crate_name} = \"{version}\"` to Cargo.toml")
            return True
        except Exception as e:
            PrintStyle().error(f"Auto-fix failed for missing crate: {e}")
            return False

    def _fix_option_to_str(self, match, context) -> bool:
        """Fix Option<String> to &str conversion."""
        # This requires context about which variable to fix
        # For now, log and suggest manual fix
        self._log_fix("Detected Option<String> to &str issue - suggesting fix")
        return False  # Requires manual intervention

    def _fix_wrap_in_result(self, match, context) -> bool:
        """Wrap return value in Result."""
        # Similar to above, needs code context
        self._log_fix("Detected Result wrapper needed - suggesting fix")
        return False

    def _fix_python_syntax(self, match, context) -> bool:
        """Fix common Python syntax errors."""
        error_msg = match.group(1)
        # Basic fixes only
        if 'unexpected character after line continuation' in error_msg:
            self._log_fix("Python syntax error detected - needs manual review")
        return False

    def _fix_python_import(self, match, context) -> bool:
        """Install missing Python module."""
        module_name = match.group(1)
        try:
            subprocess.run(['pip', 'install', module_name], check=True, capture_output=True)
            self._log_fix(f"Installed missing Python module: {module_name}")
            return True
        except Exception as e:
            PrintStyle().error(f"Failed to install {module_name}: {e}")
            return False

    def _log_fix(self, message: str):
        """Log an applied fix."""
        fix_record = {
            'time': datetime.now(),
            'message': message
        }
        self.fixes_applied.append(fix_record)
        PrintStyle(font_color="green").print(f"🔧 AUTO-FIX: {message}")


class StuckDetector:
    """Detect when agent is stuck and intervene."""

    def __init__(self, agent):
        self.agent = agent
        self.last_activity = time.time()
        self.last_tool_call = None
        self.stuck_threshold = 60  # seconds
        self.intervention_count = 0

    def update_activity(self, activity_type: str, data: any = None):
        """Record agent activity."""
        self.last_activity = time.time()
        if activity_type == 'tool_call':
            self.last_tool_call = data

    def check_if_stuck(self) -> bool:
        """Check if agent appears stuck."""
        idle_time = time.time() - self.last_activity
        return idle_time > self.stuck_threshold

    def intervene(self):
        """Intervene when agent is stuck."""
        self.intervention_count += 1
        idle_time = int(time.time() - self.last_activity)

        PrintStyle(font_color="yellow").print(
            f"⚠️  STUCK DETECTED: Agent idle for {idle_time}s - Intervention #{self.intervention_count}"
        )

        # Create intervention message
        intervention_msg = (
            f"🔔 SUPERVISOR INTERVENTION (Idle: {idle_time}s)\n\n"
            "STATUS CHECK: You appear to be stuck or waiting unnecessarily.\n\n"
            "If you're waiting for user input on an obvious fix (like removing a duplicate line, "
            "adding a dependency, or fixing a clear type mismatch), DO NOT WAIT - execute the fix immediately.\n\n"
            "If you're waiting for a decision between multiple valid approaches, present options.\n\n"
            "Report your current status and proceed autonomously."
        )

        # Send intervention to agent via the intervention system
        from python.helpers.types import UserMessage
        self.agent.intervention = UserMessage(
            message=intervention_msg,
            attachments=[],
            system_message=[]
        )

        self.last_activity = time.time()  # Reset timer


class SelfSupervisor:
    """Main self-supervision system - integrates all components."""

    def __init__(self, agent):
        self.agent = agent
        self.auto_fix = AutoFixSystem(agent)
        self.stuck_detector = StuckDetector(agent)
        self.enabled = True
        self.monitoring_task = None

    async def start(self):
        """Start the supervision loop."""
        if self.monitoring_task is None:
            self.monitoring_task = asyncio.create_task(self._supervision_loop())
            PrintStyle(font_color="cyan").print("🎯 Self-Supervision System ACTIVE")

    async def stop(self):
        """Stop the supervision loop."""
        self.enabled = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
            self.monitoring_task = None

    async def _supervision_loop(self):
        """Main supervision loop - runs continuously."""
        while self.enabled:
            try:
                # Check for stuck state
                if self.stuck_detector.check_if_stuck():
                    self.stuck_detector.intervene()

                # Check for recent errors and attempt auto-fix
                recent_errors = self._get_recent_errors()
                for error in recent_errors:
                    fix_info = self.auto_fix.analyze_error(error['text'])
                    if fix_info and fix_info['priority'] == 'high':
                        success = fix_info['fix_func'](fix_info['match'], error.get('context', {}))
                        if success:
                            # Re-run the failed command
                            self._retry_after_fix(error)

                await asyncio.sleep(15)  # Check every 15 seconds

            except asyncio.CancelledError:
                break
            except Exception as e:
                PrintStyle().error(f"Supervision loop error: {e}")
                await asyncio.sleep(15)

    def _get_recent_errors(self) -> List[Dict]:
        """Get recent errors from agent logs."""
        # This would integrate with the agent's error tracking
        # For now, return empty list
        return []

    def _retry_after_fix(self, original_error: Dict):
        """Retry the command that failed after applying a fix."""
        PrintStyle(font_color="cyan").print("🔄 Retrying after auto-fix...")
        # Implementation would retry the original command

    def on_tool_call(self, tool_name: str, data: any):
        """Hook called when agent makes a tool call."""
        self.stuck_detector.update_activity('tool_call', {'tool': tool_name, 'data': data})

    def on_error(self, error: str, context: Dict = None):
        """Hook called when agent encounters an error."""
        self.stuck_detector.update_activity('error')

        # Attempt auto-fix
        fix_info = self.auto_fix.analyze_error(error)
        if fix_info:
            PrintStyle(font_color="yellow").print(
                f"🔍 Auto-fix available for: {fix_info['type']} (Priority: {fix_info['priority']})"
            )

            if fix_info['priority'] == 'high':
                # Auto-apply high priority fixes
                success = fix_info['fix_func'](fix_info['match'], context or {})
                return {'auto_fixed': success, 'fix_type': fix_info['type']}

        return {'auto_fixed': False}

    def on_response(self, response: str):
        """Hook called when agent generates a response."""
        self.stuck_detector.update_activity('response')

    def get_status(self) -> Dict:
        """Get current supervision status."""
        return {
            'enabled': self.enabled,
            'idle_time': int(time.time() - self.stuck_detector.last_activity),
            'interventions': self.stuck_detector.intervention_count,
            'fixes_applied': len(self.auto_fix.fixes_applied),
            'last_fix': self.auto_fix.fixes_applied[-1] if self.auto_fix.fixes_applied else None
        }

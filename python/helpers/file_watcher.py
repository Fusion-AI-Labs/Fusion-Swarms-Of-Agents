"""
File Watcher - Monitors filesystem changes with callback registry.

Uses watchdog for cross-platform file system monitoring.
Supports per-path callbacks, debouncing, and pattern filtering.
"""

import asyncio
import logging
import os
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set

logger = logging.getLogger("FusionFileWatcher")


@dataclass
class WatchRule:
    """A file watch rule with callback."""
    path: str
    callback: Callable[[str, str], Any]  # (event_type, file_path) -> Any
    patterns: List[str] = field(default_factory=lambda: ["*"])
    ignore_patterns: List[str] = field(default_factory=lambda: [
        "*.pyc", "__pycache__", ".git", "*.swp", "*.swo", "*~",
    ])
    recursive: bool = True
    debounce_ms: int = 300
    enabled: bool = True


class FileWatcher:
    """
    Watchdog-based file system watcher with callback registry.

    Monitors directories for changes and dispatches events to
    registered callbacks with debouncing and pattern filtering.
    """

    def __init__(self):
        self._rules: Dict[str, WatchRule] = {}
        self._observers: Dict[str, Any] = {}
        self._last_events: Dict[str, float] = {}
        self._running = False
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    def add_watch(
        self,
        name: str,
        path: str,
        callback: Callable[[str, str], Any],
        patterns: List[str] = None,
        ignore_patterns: List[str] = None,
        recursive: bool = True,
        debounce_ms: int = 300,
    ) -> bool:
        """Register a file watch rule."""
        if not os.path.exists(path):
            logger.warning(f"Watch path does not exist: {path}")
            return False

        rule = WatchRule(
            path=os.path.abspath(path),
            callback=callback,
            patterns=patterns or ["*"],
            ignore_patterns=ignore_patterns or WatchRule.ignore_patterns,
            recursive=recursive,
            debounce_ms=debounce_ms,
        )
        self._rules[name] = rule
        logger.info(f"Added watch rule '{name}' on {path}")

        if self._running:
            self._start_observer(name, rule)

        return True

    def remove_watch(self, name: str) -> bool:
        """Remove a file watch rule."""
        if name in self._rules:
            self._stop_observer(name)
            del self._rules[name]
            return True
        return False

    def start(self):
        """Start all file watchers."""
        try:
            from watchdog.observers import Observer
        except ImportError:
            logger.warning("watchdog not installed, using polling fallback")
            self._start_polling()
            return

        self._running = True
        for name, rule in self._rules.items():
            self._start_observer(name, rule)

    def stop(self):
        """Stop all file watchers."""
        self._running = False
        for name in list(self._observers.keys()):
            self._stop_observer(name)

    def _start_observer(self, name: str, rule: WatchRule):
        """Start a watchdog observer for a rule."""
        try:
            from watchdog.observers import Observer
            from watchdog.events import FileSystemEventHandler, FileSystemEvent

            watcher = self

            class Handler(FileSystemEventHandler):
                def on_any_event(self, event: FileSystemEvent):
                    if event.is_directory:
                        return
                    src = event.src_path
                    event_type = event.event_type  # created, modified, deleted, moved

                    # Pattern filtering
                    if not watcher._matches_patterns(src, rule.patterns, rule.ignore_patterns):
                        return

                    # Debouncing
                    key = f"{name}:{src}:{event_type}"
                    now = time.time()
                    last = watcher._last_events.get(key, 0)
                    if (now - last) * 1000 < rule.debounce_ms:
                        return
                    watcher._last_events[key] = now

                    # Dispatch callback
                    try:
                        result = rule.callback(event_type, src)
                        if asyncio.iscoroutine(result):
                            loop = watcher._loop or asyncio.get_event_loop()
                            loop.call_soon_threadsafe(
                                asyncio.ensure_future, result
                            )
                    except Exception as e:
                        logger.error(f"Watch callback '{name}' error: {e}")

            observer = Observer()
            observer.schedule(Handler(), rule.path, recursive=rule.recursive)
            observer.start()
            self._observers[name] = observer
            logger.info(f"Started observer for '{name}'")
        except Exception as e:
            logger.error(f"Failed to start observer '{name}': {e}")

    def _stop_observer(self, name: str):
        """Stop a specific observer."""
        observer = self._observers.pop(name, None)
        if observer:
            try:
                observer.stop()
                observer.join(timeout=5)
            except Exception:
                pass

    def _start_polling(self):
        """Fallback polling watcher when watchdog is unavailable."""
        self._running = True
        # Simple polling implementation
        import threading

        def poll_loop():
            snapshots: Dict[str, Dict[str, float]] = {}
            while self._running:
                for name, rule in self._rules.items():
                    if not rule.enabled:
                        continue
                    current = self._snapshot_dir(rule.path, rule.recursive)
                    prev = snapshots.get(name, {})

                    # Detect changes
                    for fpath, mtime in current.items():
                        if fpath not in prev:
                            self._dispatch(name, rule, "created", fpath)
                        elif mtime != prev[fpath]:
                            self._dispatch(name, rule, "modified", fpath)
                    for fpath in prev:
                        if fpath not in current:
                            self._dispatch(name, rule, "deleted", fpath)

                    snapshots[name] = current
                time.sleep(1)

        thread = threading.Thread(target=poll_loop, daemon=True)
        thread.start()

    def _snapshot_dir(self, path: str, recursive: bool) -> Dict[str, float]:
        """Take a snapshot of file modification times."""
        snapshot = {}
        try:
            if recursive:
                for root, dirs, files in os.walk(path):
                    for f in files:
                        fp = os.path.join(root, f)
                        try:
                            snapshot[fp] = os.path.getmtime(fp)
                        except OSError:
                            pass
            else:
                for f in os.listdir(path):
                    fp = os.path.join(path, f)
                    if os.path.isfile(fp):
                        try:
                            snapshot[fp] = os.path.getmtime(fp)
                        except OSError:
                            pass
        except OSError:
            pass
        return snapshot

    def _dispatch(self, name: str, rule: WatchRule, event_type: str, file_path: str):
        """Dispatch an event to the rule's callback."""
        if not self._matches_patterns(file_path, rule.patterns, rule.ignore_patterns):
            return
        key = f"{name}:{file_path}:{event_type}"
        now = time.time()
        last = self._last_events.get(key, 0)
        if (now - last) * 1000 < rule.debounce_ms:
            return
        self._last_events[key] = now
        try:
            rule.callback(event_type, file_path)
        except Exception as e:
            logger.error(f"Watch callback '{name}' error: {e}")

    @staticmethod
    def _matches_patterns(
        path: str, patterns: List[str], ignore_patterns: List[str]
    ) -> bool:
        """Check if a path matches include patterns and doesn't match ignore patterns."""
        import fnmatch
        basename = os.path.basename(path)

        # Check ignore patterns first
        for pat in ignore_patterns:
            if fnmatch.fnmatch(basename, pat) or fnmatch.fnmatch(path, pat):
                return False

        # Check include patterns
        if patterns == ["*"]:
            return True
        for pat in patterns:
            if fnmatch.fnmatch(basename, pat) or fnmatch.fnmatch(path, pat):
                return True
        return False

    def list_watches(self) -> List[Dict[str, Any]]:
        """List all registered watches."""
        return [
            {
                "name": name,
                "path": rule.path,
                "patterns": rule.patterns,
                "recursive": rule.recursive,
                "enabled": rule.enabled,
                "active": name in self._observers,
            }
            for name, rule in self._rules.items()
        ]


# Singleton
_watcher: Optional[FileWatcher] = None


def get_file_watcher() -> FileWatcher:
    """Get or create the singleton file watcher."""
    global _watcher
    if _watcher is None:
        _watcher = FileWatcher()
    return _watcher

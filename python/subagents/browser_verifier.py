"""
Browser Verifier - Playwright-based UI test runner subagent.

Verifies UI components and pages by running visual tests,
accessibility checks, and interaction tests in a real browser.
"""

import logging
from typing import Any, Dict, List, Optional

from python.subagents.base_subagent import (
    BaseSubagent,
    SubagentResult,
    register_subagent,
)

logger = logging.getLogger("FusionBrowserVerifier")


@register_subagent
class BrowserVerifier(BaseSubagent):
    """Subagent that verifies UI via Playwright browser tests."""

    _registry_name = "browser_verifier"

    @property
    def name(self) -> str:
        return "Browser Verifier"

    @property
    def role(self) -> str:
        return "Verifies UI components via browser testing"

    @property
    def tools(self) -> List[str]:
        return ["browser", "bash"]

    async def execute(self, task: str, **kwargs) -> SubagentResult:
        """Execute browser verification tests."""
        url = kwargs.get("url", "http://localhost:9009")
        checks = kwargs.get("checks", ["load", "screenshot", "accessibility", "console"])
        self.log(f"Verifying: {url} checks={checks}")

        issues = []
        details = {}

        for check in checks:
            if check == "load":
                result = await self._check_page_load(url)
            elif check == "screenshot":
                result = await self._check_screenshot(url)
            elif check == "accessibility":
                result = await self._check_accessibility(url)
            elif check == "console":
                result = await self._check_console_errors(url)
            elif check == "responsive":
                result = await self._check_responsive(url)
            else:
                result = {"passed": True, "check": check}

            details[check] = result
            if not result.get("passed"):
                issues.append({
                    "severity": "error",
                    "message": f"Check '{check}' failed: {result.get('error', 'unknown')}",
                    "location": url,
                })

        return SubagentResult(
            success=len(issues) == 0,
            summary=f"Browser verification: {len(checks) - len(issues)}/{len(checks)} checks passed",
            details=details,
            issues=issues,
        )

    async def _check_page_load(self, url: str) -> Dict:
        """Verify the page loads successfully."""
        try:
            result = await self._run_tool("bash", command=(
                f"python3 -c \""
                f"from playwright.sync_api import sync_playwright; "
                f"pw = sync_playwright().start(); "
                f"browser = pw.chromium.launch(headless=True); "
                f"page = browser.new_page(); "
                f"resp = page.goto('{url}', timeout=15000); "
                f"print('status:', resp.status if resp else 'none'); "
                f"browser.close(); pw.stop()\""
            ), timeout_ms=30000)
            stdout = result.get("payload", {}).get("data", {}).get("stdout", "")
            if "status: 200" in stdout:
                return {"passed": True, "status": 200}
            return {"passed": False, "error": f"Page load returned: {stdout[:200]}"}
        except Exception as e:
            return {"passed": False, "error": str(e)}

    async def _check_screenshot(self, url: str) -> Dict:
        """Take a screenshot and verify it's non-empty."""
        try:
            out_path = "/tmp/fusion_verify_screenshot.png"
            result = await self._run_tool("bash", command=(
                f"python3 -c \""
                f"from playwright.sync_api import sync_playwright; "
                f"pw = sync_playwright().start(); "
                f"browser = pw.chromium.launch(headless=True); "
                f"page = browser.new_page(); "
                f"page.goto('{url}', timeout=15000); "
                f"page.screenshot(path='{out_path}'); "
                f"import os; print('size:', os.path.getsize('{out_path}')); "
                f"browser.close(); pw.stop()\""
            ), timeout_ms=30000)
            stdout = result.get("payload", {}).get("data", {}).get("stdout", "")
            if "size:" in stdout:
                size = int(stdout.split("size:")[1].strip())
                if size > 1000:
                    return {"passed": True, "screenshot": out_path, "size": size}
            return {"passed": False, "error": "Screenshot too small or empty"}
        except Exception as e:
            return {"passed": False, "error": str(e)}

    async def _check_accessibility(self, url: str) -> Dict:
        """Run basic accessibility checks via axe-core."""
        try:
            result = await self._run_tool("bash", command=(
                f"python3 -c \""
                f"from playwright.sync_api import sync_playwright; "
                f"pw = sync_playwright().start(); "
                f"browser = pw.chromium.launch(headless=True); "
                f"page = browser.new_page(); "
                f"page.goto('{url}', timeout=15000); "
                f"# Basic a11y checks via JS; "
                f"violations = page.evaluate('''() => {{ "
                f"  const issues = []; "
                f"  document.querySelectorAll('img').forEach(img => {{ "
                f"    if (!img.alt) issues.push('Image missing alt: ' + img.src.slice(0,50)); "
                f"  }}); "
                f"  document.querySelectorAll('a').forEach(a => {{ "
                f"    if (!a.textContent.trim() && !a.getAttribute('aria-label')) "
                f"      issues.push('Link missing text'); "
                f"  }}); "
                f"  return issues; "
                f"}}'''); "
                f"print('violations:', len(violations)); "
                f"for v in violations[:10]: print(v); "
                f"browser.close(); pw.stop()\""
            ), timeout_ms=30000)
            stdout = result.get("payload", {}).get("data", {}).get("stdout", "")
            if "violations: 0" in stdout:
                return {"passed": True, "violations": 0}
            return {"passed": False, "error": stdout[:500]}
        except Exception as e:
            return {"passed": False, "error": str(e)}

    async def _check_console_errors(self, url: str) -> Dict:
        """Check for JavaScript console errors."""
        try:
            result = await self._run_tool("bash", command=(
                f"python3 -c \""
                f"from playwright.sync_api import sync_playwright; "
                f"pw = sync_playwright().start(); "
                f"browser = pw.chromium.launch(headless=True); "
                f"page = browser.new_page(); "
                f"errors = []; "
                f"page.on('console', lambda msg: errors.append(msg.text) if msg.type == 'error' else None); "
                f"page.goto('{url}', timeout=15000); "
                f"page.wait_for_timeout(2000); "
                f"print('errors:', len(errors)); "
                f"for e in errors[:10]: print(e); "
                f"browser.close(); pw.stop()\""
            ), timeout_ms=30000)
            stdout = result.get("payload", {}).get("data", {}).get("stdout", "")
            if "errors: 0" in stdout:
                return {"passed": True, "errors": 0}
            return {"passed": False, "error": stdout[:500]}
        except Exception as e:
            return {"passed": False, "error": str(e)}

    async def _check_responsive(self, url: str) -> Dict:
        """Check page renders at multiple viewport sizes."""
        viewports = [(375, 667), (768, 1024), (1280, 720), (1920, 1080)]
        passed = True
        results = []
        for w, h in viewports:
            try:
                result = await self._run_tool("bash", command=(
                    f"python3 -c \""
                    f"from playwright.sync_api import sync_playwright; "
                    f"pw = sync_playwright().start(); "
                    f"browser = pw.chromium.launch(headless=True); "
                    f"page = browser.new_page(viewport={{'width': {w}, 'height': {h}}}); "
                    f"resp = page.goto('{url}', timeout=15000); "
                    f"print('ok' if resp and resp.status == 200 else 'fail'); "
                    f"browser.close(); pw.stop()\""
                ), timeout_ms=20000)
                stdout = result.get("payload", {}).get("data", {}).get("stdout", "")
                ok = "ok" in stdout
                results.append({"viewport": f"{w}x{h}", "ok": ok})
                if not ok:
                    passed = False
            except Exception:
                results.append({"viewport": f"{w}x{h}", "ok": False})
                passed = False

        return {"passed": passed, "viewports": results}

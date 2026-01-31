"""
@Browser Subagent - Specialized browser automation subagent.

Provides focused browser task execution with built-in page analysis
and structured result extraction.
"""

from python.subagents.base_subagent import BaseSubagent, SubagentResult, register_subagent


@register_subagent
class BrowserSubagent(BaseSubagent):
    _registry_name = "browser"

    @property
    def name(self) -> str:
        return "Browser"

    @property
    def role(self) -> str:
        return "Automates browser tasks: navigation, scraping, form filling, testing"

    @property
    def tools(self) -> list:
        return ["browser_tools"]

    async def execute(self, task: str, **kwargs) -> SubagentResult:
        """Execute a browser automation task."""
        url = kwargs.get("url", "")
        mode = kwargs.get("mode", "navigate")

        try:
            from python.tools.browser_tools import (
                _get_browser, _get_context, check_url_allowed
            )
            import json
            import time
            from python.helpers import files
            import os

            if url and not check_url_allowed(url):
                return SubagentResult(success=False, summary=f"URL not allowed: {url}")

            context = await _get_context()
            pages = context.pages
            page = pages[-1] if pages else await context.new_page()

            if mode == "navigate":
                return await self._navigate_and_analyze(page, url)
            elif mode == "scrape":
                return await self._scrape(page, url, kwargs.get("selector", "body"))
            elif mode == "fill":
                return await self._fill_and_submit(page, url, kwargs.get("fields", {}), kwargs.get("submit"))
            elif mode == "test":
                return await self._test_page(page, url)
            else:
                return SubagentResult(success=False, summary=f"Unknown mode: {mode}")

        except Exception as e:
            return SubagentResult(success=False, summary=f"Browser error: {e}")

    async def _navigate_and_analyze(self, page, url: str) -> SubagentResult:
        """Navigate to URL and analyze the page."""
        await page.goto(url, wait_until="networkidle")
        title = await page.title()
        page_url = page.url

        # Get page metrics
        metrics = await page.evaluate("""() => ({
            title: document.title,
            links: document.querySelectorAll('a').length,
            images: document.querySelectorAll('img').length,
            forms: document.querySelectorAll('form').length,
            buttons: document.querySelectorAll('button').length,
            inputs: document.querySelectorAll('input').length,
        })""")

        return SubagentResult(
            success=True,
            summary=f"Page loaded: {title}",
            details={
                "url": page_url,
                "title": title,
                "elements": metrics,
            },
        )

    async def _scrape(self, page, url: str, selector: str) -> SubagentResult:
        """Scrape content from a page."""
        if url:
            await page.goto(url, wait_until="networkidle")

        content = await page.evaluate(
            f'document.querySelector("{selector}")?.innerText || ""'
        )

        if len(content) > 10000:
            content = content[:10000] + "..."

        return SubagentResult(
            success=bool(content),
            summary=f"Scraped {len(content)} chars from {selector}",
            details={"content": content, "selector": selector},
        )

    async def _fill_and_submit(self, page, url: str, fields: dict, submit: str = None) -> SubagentResult:
        """Fill a form and submit."""
        if url:
            await page.goto(url, wait_until="networkidle")

        filled = []
        for selector, value in fields.items():
            try:
                await page.fill(selector, str(value))
                filled.append(selector)
            except Exception as e:
                return SubagentResult(
                    success=False,
                    summary=f"Failed to fill {selector}: {e}",
                    issues=[{"severity": "error", "message": str(e), "location": selector}],
                )

        if submit:
            await page.click(submit)
            await page.wait_for_load_state("networkidle")

        return SubagentResult(
            success=True,
            summary=f"Filled {len(filled)} fields" + (" and submitted" if submit else ""),
            details={"filled": filled, "submitted": bool(submit)},
        )

    async def _test_page(self, page, url: str) -> SubagentResult:
        """Run basic page tests."""
        if url:
            await page.goto(url, wait_until="networkidle")

        issues = []
        title = await page.title()

        # Check title
        if not title:
            issues.append({"severity": "warning", "message": "Page has no title", "location": url})

        # Check for console errors
        context = page.context
        console_messages = getattr(context, "_console_messages", [])
        errors = [m for m in console_messages if m.get("type") == "error"]
        if errors:
            for err in errors[:5]:
                issues.append({"severity": "error", "message": f"Console error: {err.get('text', '')}", "location": url})

        # Check for broken images
        broken = await page.evaluate("""() => {
            const imgs = document.querySelectorAll('img');
            return Array.from(imgs).filter(img => !img.complete || img.naturalHeight === 0).length;
        }""")
        if broken:
            issues.append({"severity": "warning", "message": f"{broken} broken images", "location": url})

        return SubagentResult(
            success=not any(i["severity"] == "error" for i in issues),
            summary=f"Page test: {len(issues)} issues on {url}",
            details={"title": title, "url": page.url},
            issues=issues,
        )

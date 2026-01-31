"""
Browser Tools - Low-level browser operations for Fusion Swarms agents.

Provides direct Playwright browser control for:
- Coordinate-based clicking (P3-002)
- Screenshot capture (P3-003)
- DOM snapshot (P3-004)
- Console reading (P3-005)
- Video recording (P3-006)
- Tab management (P3-007)
- Form filling (P3-008)
- Dialog handling (P3-009)
- PDF export (P3-010)
- JS evaluation (P3-011)
- Session persistence (P3-012)
- URL allowlist (P3-013)
"""

import asyncio
import base64
import json
import os
import time
from typing import Optional

from python.helpers.tool import Tool, Response
from python.helpers.playwright import ensure_playwright_binary, get_playwright_cache_dir
from python.helpers import files
from python.helpers.print_style import PrintStyle

# Lazy import playwright
_playwright = None
_browser = None
_context = None


async def _get_browser():
    """Get or create a shared Playwright browser instance."""
    global _playwright, _browser, _context
    if _browser is None:
        from playwright.async_api import async_playwright
        _playwright = await async_playwright().start()
        pw_binary = ensure_playwright_binary()
        _browser = await _playwright.chromium.launch(
            headless=True,
            executable_path=str(pw_binary),
            args=["--headless=new", "--no-sandbox"],
        )
    return _browser


async def _get_context(persistent: bool = False, session_id: str = "default"):
    """Get or create a browser context."""
    global _context
    browser = await _get_browser()
    if _context is None or not persistent:
        _context = await browser.new_context(
            viewport={"width": 1280, "height": 720},
            record_video_dir=files.get_abs_path("tmp/browser/videos") if persistent else None,
        )
        # Add console listener
        _context._console_messages = []

    return _context


# URL allowlist (P3-013)
_URL_ALLOWLIST: list[str] = []  # Empty = allow all


def set_url_allowlist(patterns: list[str]):
    """Set URL allowlist patterns. Empty list allows all URLs."""
    global _URL_ALLOWLIST
    _URL_ALLOWLIST = patterns


def check_url_allowed(url: str) -> bool:
    """Check if a URL is allowed by the allowlist."""
    if not _URL_ALLOWLIST:
        return True
    import re
    for pattern in _URL_ALLOWLIST:
        if re.match(pattern.replace("*", ".*"), url):
            return True
    return False


class BrowserTools(Tool):
    """Low-level browser tool for direct Playwright operations."""

    async def execute(self, **kwargs) -> Response:
        method = self.args.get("method", self.method or "screenshot")

        try:
            if method == "click":
                return await self._click()
            elif method == "screenshot":
                return await self._screenshot()
            elif method == "dom_snapshot":
                return await self._dom_snapshot()
            elif method == "console":
                return await self._console()
            elif method == "record_start":
                return await self._record_start()
            elif method == "record_stop":
                return await self._record_stop()
            elif method == "tabs":
                return await self._tabs()
            elif method == "tab_new":
                return await self._tab_new()
            elif method == "tab_close":
                return await self._tab_close()
            elif method == "tab_switch":
                return await self._tab_switch()
            elif method == "fill_form":
                return await self._fill_form()
            elif method == "dialog":
                return await self._dialog()
            elif method == "pdf":
                return await self._pdf()
            elif method == "evaluate":
                return await self._evaluate()
            elif method == "navigate":
                return await self._navigate()
            elif method == "set_allowlist":
                return await self._set_allowlist()
            else:
                return Response(message=f"Unknown browser method: {method}", break_loop=False)
        except Exception as e:
            return Response(message=f"Browser tool error: {e}", break_loop=False)

    async def _get_page(self):
        """Get current page or create one."""
        context = await _get_context()
        pages = context.pages
        if pages:
            return pages[-1]
        page = await context.new_page()
        # Attach console listener
        page.on("console", lambda msg: context._console_messages.append({
            "type": msg.type,
            "text": msg.text,
            "timestamp": time.time(),
        }))
        return page

    # P3-002: Coordinate-based clicking
    async def _click(self) -> Response:
        page = await self._get_page()
        x = self.args.get("x", 0)
        y = self.args.get("y", 0)
        selector = self.args.get("selector")
        button = self.args.get("button", "left")
        click_count = self.args.get("click_count", 1)

        if selector:
            await page.click(selector, button=button, click_count=click_count)
            return Response(message=f"Clicked selector: {selector}", break_loop=False)
        else:
            await page.mouse.click(float(x), float(y), button=button, click_count=click_count)
            return Response(message=f"Clicked at ({x}, {y})", break_loop=False)

    # P3-003: Screenshot capture
    async def _screenshot(self) -> Response:
        page = await self._get_page()
        full_page = self.args.get("full_page", False)
        selector = self.args.get("selector")
        output_path = self.args.get("path")

        if not output_path:
            output_path = files.get_abs_path(f"tmp/browser/screenshots/screenshot_{int(time.time())}.png")
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

        if selector:
            element = await page.query_selector(selector)
            if element:
                await element.screenshot(path=output_path)
            else:
                return Response(message=f"Selector not found: {selector}", break_loop=False)
        else:
            await page.screenshot(path=output_path, full_page=full_page)

        return Response(message=f"Screenshot saved: {output_path}", break_loop=False)

    # P3-004: DOM snapshot
    async def _dom_snapshot(self) -> Response:
        page = await self._get_page()
        selector = self.args.get("selector", "body")
        include_styles = self.args.get("include_styles", False)

        if include_styles:
            html = await page.content()
        else:
            html = await page.evaluate(f'document.querySelector("{selector}")?.outerHTML || ""')

        # Truncate if too large
        if len(html) > 50000:
            html = html[:50000] + f"\n... (truncated, total {len(html)} chars)"

        return Response(message=html, break_loop=False)

    # P3-005: Console reading
    async def _console(self) -> Response:
        context = await _get_context()
        messages = getattr(context, "_console_messages", [])
        limit = self.args.get("limit", 50)
        type_filter = self.args.get("type")

        filtered = messages
        if type_filter:
            filtered = [m for m in messages if m["type"] == type_filter]

        recent = filtered[-limit:]
        output = json.dumps(recent, indent=2)
        return Response(message=f"Console messages ({len(recent)}):\n{output}", break_loop=False)

    # P3-006: Video recording
    async def _record_start(self) -> Response:
        video_dir = files.get_abs_path("tmp/browser/videos")
        os.makedirs(video_dir, exist_ok=True)
        browser = await _get_browser()
        global _context
        if _context:
            for page in _context.pages:
                await page.close()
            await _context.close()
        _context = await browser.new_context(
            viewport={"width": 1280, "height": 720},
            record_video_dir=video_dir,
            record_video_size={"width": 1280, "height": 720},
        )
        _context._console_messages = []
        page = await _context.new_page()
        url = self.args.get("url", "about:blank")
        if check_url_allowed(url):
            await page.goto(url)
        return Response(message=f"Video recording started. Output dir: {video_dir}", break_loop=False)

    async def _record_stop(self) -> Response:
        context = await _get_context()
        pages = context.pages
        video_paths = []
        for page in pages:
            if page.video:
                path = await page.video.path()
                video_paths.append(str(path))
        await context.close()
        global _context
        _context = None
        return Response(
            message=f"Recording stopped. Videos: {json.dumps(video_paths)}",
            break_loop=False,
        )

    # P3-007: Tab management
    async def _tabs(self) -> Response:
        context = await _get_context()
        tabs = []
        for i, page in enumerate(context.pages):
            tabs.append({"index": i, "url": page.url, "title": await page.title()})
        return Response(message=json.dumps(tabs, indent=2), break_loop=False)

    async def _tab_new(self) -> Response:
        context = await _get_context()
        page = await context.new_page()
        url = self.args.get("url", "about:blank")
        if check_url_allowed(url):
            await page.goto(url)
        else:
            return Response(message=f"URL not allowed: {url}", break_loop=False)
        return Response(message=f"New tab opened: {url}", break_loop=False)

    async def _tab_close(self) -> Response:
        context = await _get_context()
        index = self.args.get("index", -1)
        pages = context.pages
        if not pages:
            return Response(message="No tabs to close", break_loop=False)
        idx = int(index) if int(index) >= 0 else len(pages) - 1
        if idx < len(pages):
            await pages[idx].close()
            return Response(message=f"Closed tab {idx}", break_loop=False)
        return Response(message=f"Tab index {idx} out of range", break_loop=False)

    async def _tab_switch(self) -> Response:
        context = await _get_context()
        index = int(self.args.get("index", 0))
        pages = context.pages
        if 0 <= index < len(pages):
            await pages[index].bring_to_front()
            return Response(message=f"Switched to tab {index}: {pages[index].url}", break_loop=False)
        return Response(message=f"Tab index {index} out of range", break_loop=False)

    # P3-008: Form filling
    async def _fill_form(self) -> Response:
        page = await self._get_page()
        fields = self.args.get("fields", {})
        submit_selector = self.args.get("submit")
        results = []

        for selector, value in fields.items():
            try:
                await page.fill(selector, str(value))
                results.append(f"Filled {selector}")
            except Exception as e:
                results.append(f"Failed {selector}: {e}")

        if submit_selector:
            await page.click(submit_selector)
            results.append(f"Submitted via {submit_selector}")

        return Response(message="\n".join(results), break_loop=False)

    # P3-009: Dialog handling
    async def _dialog(self) -> Response:
        page = await self._get_page()
        action = self.args.get("action", "accept")
        prompt_text = self.args.get("prompt_text")

        dialog_handled = asyncio.Event()
        dialog_info = {}

        async def handle_dialog(dialog):
            dialog_info["type"] = dialog.type
            dialog_info["message"] = dialog.message
            dialog_info["default"] = dialog.default_value
            if action == "dismiss":
                await dialog.dismiss()
            else:
                await dialog.accept(prompt_text or dialog.default_value)
            dialog_handled.set()

        page.on("dialog", handle_dialog)

        # Wait briefly for a dialog
        try:
            await asyncio.wait_for(dialog_handled.wait(), timeout=5.0)
            return Response(
                message=f"Dialog handled ({action}): {json.dumps(dialog_info)}",
                break_loop=False,
            )
        except asyncio.TimeoutError:
            return Response(message="No dialog appeared within timeout", break_loop=False)
        finally:
            page.remove_listener("dialog", handle_dialog)

    # P3-010: PDF export
    async def _pdf(self) -> Response:
        page = await self._get_page()
        output_path = self.args.get("path")
        if not output_path:
            output_path = files.get_abs_path(f"tmp/browser/pdfs/page_{int(time.time())}.pdf")
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

        await page.pdf(
            path=output_path,
            format=self.args.get("format", "A4"),
            print_background=self.args.get("print_background", True),
        )
        return Response(message=f"PDF exported: {output_path}", break_loop=False)

    # P3-011: JS evaluation
    async def _evaluate(self) -> Response:
        page = await self._get_page()
        expression = self.args.get("expression", "")
        if not expression:
            return Response(message="No JS expression provided", break_loop=False)

        result = await page.evaluate(expression)
        output = json.dumps(result, indent=2, default=str) if result is not None else "undefined"
        return Response(message=f"Result: {output}", break_loop=False)

    # P3-013: URL allowlist
    async def _set_allowlist(self) -> Response:
        patterns = self.args.get("patterns", [])
        set_url_allowlist(patterns)
        return Response(
            message=f"URL allowlist set: {json.dumps(patterns)}" if patterns else "URL allowlist cleared (all URLs allowed)",
            break_loop=False,
        )

    # Navigation helper
    async def _navigate(self) -> Response:
        page = await self._get_page()
        url = self.args.get("url", "")
        if not url:
            return Response(message="No URL provided", break_loop=False)
        if not check_url_allowed(url):
            return Response(message=f"URL not allowed by allowlist: {url}", break_loop=False)
        await page.goto(url, wait_until=self.args.get("wait_until", "load"))
        title = await page.title()
        return Response(message=f"Navigated to: {url}\nTitle: {title}", break_loop=False)

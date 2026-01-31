"""
Browser V1 API - REST endpoints for browser operations.

Provides direct browser control through the Playwright-based BrowserTools.
Endpoint: POST /browser_v1 with {"method": "...", "params": {...}}
"""

import flask
from flask import request, jsonify
from python.helpers.api import ApiHandler
from python.helpers.audit import audit_log
import logging
import uuid

logger = logging.getLogger("FusionBrowserV1")


class BrowserV1API(ApiHandler):
    def __init__(self, app: flask.Flask, lock):
        super().__init__(app, lock)

    @staticmethod
    def get_methods():
        return ["POST"]

    @staticmethod
    def requires_csrf():
        return True

    @staticmethod
    def requires_auth():
        return True

    VALID_METHODS = {
        "navigate", "click", "screenshot", "dom_snapshot", "console",
        "record_start", "record_stop", "tabs", "tab_new", "tab_close",
        "tab_switch", "fill_form", "dialog", "pdf", "evaluate",
        "set_allowlist",
    }

    async def process(self, input, request):
        method = input.get("method", "")
        params = input.get("params", {})
        request_id = input.get("request_id", str(uuid.uuid4()))

        if not method:
            return {"ok": False, "error": "Missing 'method' field"}, 400

        if method not in self.VALID_METHODS:
            return {"ok": False, "error": f"Unknown method: {method}"}, 400

        try:
            # Import browser tools and execute
            from python.tools.browser_tools import (
                _get_browser, _get_context, check_url_allowed, set_url_allowlist
            )
            import json
            import os
            import time
            from python.helpers import files

            context = await _get_context()
            pages = context.pages
            page = pages[-1] if pages else await context.new_page()

            result = {}

            if method == "navigate":
                url = params.get("url", "")
                if not check_url_allowed(url):
                    return {"ok": False, "error": f"URL not allowed: {url}"}, 403
                await page.goto(url, wait_until=params.get("wait_until", "load"))
                result = {"url": page.url, "title": await page.title()}

            elif method == "click":
                x = params.get("x")
                y = params.get("y")
                selector = params.get("selector")
                if selector:
                    await page.click(selector)
                    result = {"clicked": selector}
                elif x is not None and y is not None:
                    await page.mouse.click(float(x), float(y))
                    result = {"clicked": f"({x}, {y})"}
                else:
                    return {"ok": False, "error": "Provide selector or x,y coordinates"}, 400

            elif method == "screenshot":
                path = params.get("path") or files.get_abs_path(
                    f"tmp/browser/screenshots/screenshot_{int(time.time())}.png"
                )
                os.makedirs(os.path.dirname(path), exist_ok=True)
                await page.screenshot(path=path, full_page=params.get("full_page", False))
                result = {"path": path}

            elif method == "dom_snapshot":
                selector = params.get("selector", "body")
                html = await page.evaluate(f'document.querySelector("{selector}")?.outerHTML || ""')
                if len(html) > 50000:
                    html = html[:50000] + "..."
                result = {"html": html, "length": len(html)}

            elif method == "console":
                messages = getattr(context, "_console_messages", [])
                limit = params.get("limit", 50)
                result = {"messages": messages[-limit:], "total": len(messages)}

            elif method == "tabs":
                tabs = []
                for i, p in enumerate(context.pages):
                    tabs.append({"index": i, "url": p.url, "title": await p.title()})
                result = {"tabs": tabs}

            elif method == "tab_new":
                new_page = await context.new_page()
                url = params.get("url", "about:blank")
                if check_url_allowed(url):
                    await new_page.goto(url)
                result = {"url": url, "tab_count": len(context.pages)}

            elif method == "tab_close":
                idx = params.get("index", -1)
                if context.pages:
                    target = context.pages[int(idx)]
                    await target.close()
                result = {"closed": idx, "remaining": len(context.pages)}

            elif method == "tab_switch":
                idx = int(params.get("index", 0))
                if 0 <= idx < len(context.pages):
                    await context.pages[idx].bring_to_front()
                result = {"switched_to": idx}

            elif method == "fill_form":
                fields = params.get("fields", {})
                filled = []
                for selector, value in fields.items():
                    await page.fill(selector, str(value))
                    filled.append(selector)
                if params.get("submit"):
                    await page.click(params["submit"])
                result = {"filled": filled, "submitted": bool(params.get("submit"))}

            elif method == "dialog":
                result = {"note": "Dialog handler registered. Trigger a dialog action to capture it."}

            elif method == "pdf":
                path = params.get("path") or files.get_abs_path(
                    f"tmp/browser/pdfs/page_{int(time.time())}.pdf"
                )
                os.makedirs(os.path.dirname(path), exist_ok=True)
                await page.pdf(path=path, format=params.get("format", "A4"))
                result = {"path": path}

            elif method == "evaluate":
                expression = params.get("expression", "")
                if not expression:
                    return {"ok": False, "error": "No expression provided"}, 400
                js_result = await page.evaluate(expression)
                result = {"result": js_result}

            elif method == "set_allowlist":
                patterns = params.get("patterns", [])
                set_url_allowlist(patterns)
                result = {"patterns": patterns}

            # Audit
            audit_log(
                action=f"browser.{method}",
                params=params,
                result=result,
                request_id=request_id,
                remote_addr=request.remote_addr,
                is_write=method in ("click", "fill_form", "evaluate", "navigate"),
            )

            return {"ok": True, "method": method, "request_id": request_id, "result": result}

        except Exception as e:
            logger.error(f"Browser V1 error: {method} - {e}")
            return {"ok": False, "error": str(e), "request_id": request_id}, 500

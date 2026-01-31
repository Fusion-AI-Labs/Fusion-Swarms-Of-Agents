"""
Browser Automation API — Extended Playwright integration for the Tools & Browser dashboard.
Provides screenshot capture, visual regression, performance metrics, and browser automation.
"""
import logging
import os
import json
import time
import base64
import hashlib
import uuid
from pathlib import Path
from typing import Dict, Any, Optional, List

logger = logging.getLogger("FusionBrowserAutomation")

PROJECT_ROOT = Path(__file__).parent.parent.parent
SCREENSHOTS_DIR = PROJECT_ROOT / "tmp" / "browser" / "screenshots"
PDFS_DIR = PROJECT_ROOT / "tmp" / "browser" / "pdfs"
BASELINES_DIR = PROJECT_ROOT / "tmp" / "browser" / "baselines"

# ---------------------------------------------------------------------------
# Session manager — keeps track of named Playwright browser contexts
# ---------------------------------------------------------------------------

_sessions: Dict[str, Dict[str, Any]] = {}


async def _ensure_playwright():
    """Lazy-import and launch Playwright.  Returns (playwright, browser) tuple.
    Raises ImportError when Playwright is not installed.
    """
    try:
        from playwright.async_api import async_playwright  # noqa: WPS433
    except ImportError:
        raise ImportError(
            "playwright is not installed. "
            "Install it with:  pip install playwright && playwright install chromium"
        )

    # Reuse a module-level browser if one already exists and is connected
    global _pw_instance, _browser_instance  # noqa: WPS420
    if "_pw_instance" not in globals() or _pw_instance is None:
        _pw_instance = await async_playwright().start()
        _browser_instance = await _pw_instance.chromium.launch(headless=True)
    elif not _browser_instance.is_connected():
        _browser_instance = await _pw_instance.chromium.launch(headless=True)

    return _pw_instance, _browser_instance


async def _get_or_create_session(session_id: Optional[str] = None,
                                  viewport: Optional[Dict[str, int]] = None):
    """Return (session_id, context, page) for a given session_id.

    If *session_id* is ``None`` a new ephemeral session is created.
    """
    _, browser = await _ensure_playwright()

    if session_id and session_id in _sessions:
        ctx = _sessions[session_id]["context"]
        pages = ctx.pages
        page = pages[-1] if pages else await ctx.new_page()
        _sessions[session_id]["last_used"] = time.time()
        return session_id, ctx, page

    vp = viewport or {"width": 1920, "height": 1080}
    ctx = await browser.new_context(viewport=vp)
    page = await ctx.new_page()
    sid = session_id or str(uuid.uuid4())[:12]
    _sessions[sid] = {
        "context": ctx,
        "created_at": time.time(),
        "last_used": time.time(),
        "viewport": vp,
    }
    return sid, ctx, page


async def _close_session(session_id: str) -> bool:
    """Close and remove a session.  Returns True if it existed."""
    entry = _sessions.pop(session_id, None)
    if entry:
        try:
            await entry["context"].close()
        except Exception:
            pass
        return True
    return False


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ensure_dirs():
    """Create output directories if they do not exist."""
    for d in (SCREENSHOTS_DIR, PDFS_DIR, BASELINES_DIR):
        d.mkdir(parents=True, exist_ok=True)


def _pixel_diff(img_a_bytes: bytes, img_b_bytes: bytes) -> Dict[str, Any]:
    """Compute a simple pixel-level diff between two PNG images.

    Tries to use Pillow for real pixel comparison.  Falls back to a byte-level
    hash comparison when Pillow is unavailable.
    """
    try:
        from PIL import Image  # noqa: WPS433
        import io

        a = Image.open(io.BytesIO(img_a_bytes)).convert("RGBA")
        b = Image.open(io.BytesIO(img_b_bytes)).convert("RGBA")

        if a.size != b.size:
            return {
                "match": False,
                "reason": "size_mismatch",
                "baseline_size": list(a.size),
                "current_size": list(b.size),
                "diff_percent": 100.0,
            }

        pixels_a = list(a.getdata())
        pixels_b = list(b.getdata())
        total = len(pixels_a)
        diff_count = sum(1 for pa, pb in zip(pixels_a, pixels_b) if pa != pb)
        diff_pct = round((diff_count / total) * 100, 4) if total else 0.0

        return {
            "match": diff_count == 0,
            "total_pixels": total,
            "diff_pixels": diff_count,
            "diff_percent": diff_pct,
        }
    except ImportError:
        # Fallback: hash comparison only
        hash_a = hashlib.sha256(img_a_bytes).hexdigest()
        hash_b = hashlib.sha256(img_b_bytes).hexdigest()
        return {
            "match": hash_a == hash_b,
            "method": "hash_only",
            "baseline_hash": hash_a,
            "current_hash": hash_b,
            "note": "Install Pillow for pixel-level comparison.",
        }


# ---------------------------------------------------------------------------
# Route registration
# ---------------------------------------------------------------------------

def register_browser_automation_routes(app):
    """Register extended browser automation routes."""

    # ------------------------------------------------------------------
    # Screenshot capture
    # ------------------------------------------------------------------
    @app.route("/api/browser/screenshot", methods=["POST"])
    async def browser_screenshot():
        """Take a screenshot of a URL.

        Body: {
            "url": "https://example.com",
            "viewport": {"width": 1920, "height": 1080},
            "full_page": true,
            "session_id": null,
            "save": true
        }
        Returns: { "image_base64": "...", "saved_path": "...", "session_id": "..." }
        """
        from flask import request as req
        data = req.json if hasattr(req, "json") and req.json else {}

        url = data.get("url")
        if not url:
            return {"error": "Missing 'url' field"}, 400

        viewport = data.get("viewport", {"width": 1920, "height": 1080})
        full_page = data.get("full_page", True)
        session_id = data.get("session_id")
        should_save = data.get("save", True)

        try:
            sid, ctx, page = await _get_or_create_session(session_id, viewport)
            await page.goto(url, wait_until="networkidle", timeout=30000)

            screenshot_bytes = await page.screenshot(full_page=full_page)
            image_b64 = base64.b64encode(screenshot_bytes).decode("utf-8")

            saved_path = None
            if should_save:
                _ensure_dirs()
                fname = f"screenshot_{int(time.time())}_{sid}.png"
                saved_path = str(SCREENSHOTS_DIR / fname)
                with open(saved_path, "wb") as f:
                    f.write(screenshot_bytes)

            return {
                "ok": True,
                "image_base64": image_b64,
                "saved_path": saved_path,
                "session_id": sid,
                "url": url,
                "viewport": viewport,
                "timestamp": time.time(),
            }
        except ImportError as e:
            return {"ok": False, "error": str(e)}, 501
        except Exception as e:
            logger.error(f"Screenshot error: {e}")
            return {"ok": False, "error": str(e)}, 500

    # ------------------------------------------------------------------
    # Page navigation and interaction
    # ------------------------------------------------------------------
    @app.route("/api/browser/navigate", methods=["POST"])
    async def browser_navigate():
        """Navigate and interact with a page.

        Body: {
            "url": "https://example.com",
            "session_id": null,
            "viewport": {"width": 1920, "height": 1080},
            "wait_until": "networkidle",
            "actions": [
                {"type": "click", "selector": "#btn"},
                {"type": "fill", "selector": "#email", "value": "a@b.com"},
                {"type": "select", "selector": "#role", "value": "admin"},
                {"type": "check", "selector": "#agree"},
                {"type": "wait", "ms": 1000},
                {"type": "evaluate", "expression": "document.title"},
                {"type": "screenshot"}
            ]
        }
        """
        from flask import request as req
        data = req.json if hasattr(req, "json") and req.json else {}

        url = data.get("url")
        actions = data.get("actions", [])
        session_id = data.get("session_id")
        viewport = data.get("viewport")
        wait_until = data.get("wait_until", "networkidle")

        if not url and not session_id:
            return {"error": "Provide 'url' or 'session_id'"}, 400

        try:
            sid, ctx, page = await _get_or_create_session(session_id, viewport)

            if url:
                await page.goto(url, wait_until=wait_until, timeout=30000)

            results: List[Dict[str, Any]] = []
            for idx, action in enumerate(actions):
                atype = action.get("type", "")
                try:
                    if atype == "click":
                        selector = action.get("selector")
                        if selector:
                            await page.click(selector, timeout=action.get("timeout", 5000))
                        else:
                            x, y = action.get("x", 0), action.get("y", 0)
                            await page.mouse.click(float(x), float(y))
                        results.append({"index": idx, "type": atype, "ok": True})

                    elif atype == "fill":
                        await page.fill(action["selector"], str(action.get("value", "")))
                        results.append({"index": idx, "type": atype, "ok": True})

                    elif atype == "select":
                        await page.select_option(action["selector"], action.get("value", ""))
                        results.append({"index": idx, "type": atype, "ok": True})

                    elif atype == "check":
                        await page.check(action["selector"])
                        results.append({"index": idx, "type": atype, "ok": True})

                    elif atype == "uncheck":
                        await page.uncheck(action["selector"])
                        results.append({"index": idx, "type": atype, "ok": True})

                    elif atype == "hover":
                        await page.hover(action["selector"])
                        results.append({"index": idx, "type": atype, "ok": True})

                    elif atype == "wait":
                        ms = int(action.get("ms", 1000))
                        await page.wait_for_timeout(ms)
                        results.append({"index": idx, "type": atype, "ok": True, "ms": ms})

                    elif atype == "wait_for_selector":
                        sel = action["selector"]
                        await page.wait_for_selector(sel, timeout=action.get("timeout", 10000))
                        results.append({"index": idx, "type": atype, "ok": True})

                    elif atype == "evaluate":
                        val = await page.evaluate(action.get("expression", "null"))
                        results.append({"index": idx, "type": atype, "ok": True, "value": val})

                    elif atype == "screenshot":
                        _ensure_dirs()
                        fname = f"action_{int(time.time())}_{idx}.png"
                        path = str(SCREENSHOTS_DIR / fname)
                        await page.screenshot(path=path, full_page=action.get("full_page", False))
                        results.append({"index": idx, "type": atype, "ok": True, "path": path})

                    elif atype == "type":
                        await page.type(action["selector"], str(action.get("value", "")),
                                        delay=action.get("delay", 50))
                        results.append({"index": idx, "type": atype, "ok": True})

                    elif atype == "press":
                        await page.press(action.get("selector", "body"), action["key"])
                        results.append({"index": idx, "type": atype, "ok": True})

                    else:
                        results.append({"index": idx, "type": atype, "ok": False, "error": f"Unknown action type: {atype}"})
                except Exception as ae:
                    results.append({"index": idx, "type": atype, "ok": False, "error": str(ae)})
                    if action.get("stop_on_error", False):
                        break

            return {
                "ok": True,
                "session_id": sid,
                "url": page.url,
                "title": await page.title(),
                "action_results": results,
            }
        except ImportError as e:
            return {"ok": False, "error": str(e)}, 501
        except Exception as e:
            logger.error(f"Navigate error: {e}")
            return {"ok": False, "error": str(e)}, 500

    # ------------------------------------------------------------------
    # Visual regression — compare screenshots
    # ------------------------------------------------------------------
    @app.route("/api/browser/compare", methods=["POST"])
    async def browser_compare():
        """Visual regression: compare a baseline screenshot with a fresh capture.

        Body: {
            "baseline_path": "/path/to/baseline.png",
            "current_url": "https://example.com",
            "viewport": {"width": 1920, "height": 1080},
            "full_page": true,
            "threshold": 0.1
        }
        Returns diff information and whether the pages match within threshold.
        """
        from flask import request as req
        data = req.json if hasattr(req, "json") and req.json else {}

        baseline_path = data.get("baseline_path")
        current_url = data.get("current_url")
        threshold = float(data.get("threshold", 0.1))  # percent

        if not baseline_path or not current_url:
            return {"error": "Both 'baseline_path' and 'current_url' are required"}, 400

        if not os.path.isfile(baseline_path):
            return {"error": f"Baseline file not found: {baseline_path}"}, 404

        try:
            viewport = data.get("viewport", {"width": 1920, "height": 1080})
            full_page = data.get("full_page", True)

            sid, ctx, page = await _get_or_create_session(None, viewport)
            await page.goto(current_url, wait_until="networkidle", timeout=30000)
            current_bytes = await page.screenshot(full_page=full_page)
            await _close_session(sid)

            with open(baseline_path, "rb") as f:
                baseline_bytes = f.read()

            # Save current screenshot for reference
            _ensure_dirs()
            current_path = str(SCREENSHOTS_DIR / f"compare_current_{int(time.time())}.png")
            with open(current_path, "wb") as f:
                f.write(current_bytes)

            diff = _pixel_diff(baseline_bytes, current_bytes)
            diff_pct = diff.get("diff_percent", 100.0 if not diff.get("match") else 0.0)
            within_threshold = diff_pct <= threshold

            return {
                "ok": True,
                "within_threshold": within_threshold,
                "threshold": threshold,
                "diff": diff,
                "baseline_path": baseline_path,
                "current_path": current_path,
                "current_url": current_url,
            }
        except ImportError as e:
            return {"ok": False, "error": str(e)}, 501
        except Exception as e:
            logger.error(f"Compare error: {e}")
            return {"ok": False, "error": str(e)}, 500

    # ------------------------------------------------------------------
    # Save a baseline screenshot for future comparisons
    # ------------------------------------------------------------------
    @app.route("/api/browser/baseline", methods=["POST"])
    async def browser_save_baseline():
        """Save a baseline screenshot for visual regression testing.

        Body: { "url": "...", "name": "homepage", "viewport": {...}, "full_page": true }
        """
        from flask import request as req
        data = req.json if hasattr(req, "json") and req.json else {}

        url = data.get("url")
        name = data.get("name", f"baseline_{int(time.time())}")
        if not url:
            return {"error": "Missing 'url' field"}, 400

        try:
            viewport = data.get("viewport", {"width": 1920, "height": 1080})
            sid, ctx, page = await _get_or_create_session(None, viewport)
            await page.goto(url, wait_until="networkidle", timeout=30000)
            screenshot_bytes = await page.screenshot(full_page=data.get("full_page", True))
            await _close_session(sid)

            _ensure_dirs()
            safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in name)
            path = str(BASELINES_DIR / f"{safe_name}.png")
            with open(path, "wb") as f:
                f.write(screenshot_bytes)

            return {
                "ok": True,
                "name": name,
                "path": path,
                "url": url,
                "timestamp": time.time(),
            }
        except ImportError as e:
            return {"ok": False, "error": str(e)}, 501
        except Exception as e:
            logger.error(f"Baseline save error: {e}")
            return {"ok": False, "error": str(e)}, 500

    # ------------------------------------------------------------------
    # Form filling automation
    # ------------------------------------------------------------------
    @app.route("/api/browser/form", methods=["POST"])
    async def browser_fill_form():
        """Fill and optionally submit a form.

        Body: {
            "url": "https://example.com/signup",
            "fields": {
                "#name": "Alice",
                "#email": "alice@example.com",
                "select#country": "US"
            },
            "submit_selector": "#submit-btn",
            "session_id": null,
            "screenshot_after": true
        }
        """
        from flask import request as req
        data = req.json if hasattr(req, "json") and req.json else {}

        url = data.get("url")
        fields = data.get("fields", {})
        submit_selector = data.get("submit_selector")
        session_id = data.get("session_id")
        screenshot_after = data.get("screenshot_after", False)

        if not url and not session_id:
            return {"error": "Provide 'url' or 'session_id'"}, 400
        if not fields:
            return {"error": "No 'fields' provided"}, 400

        try:
            sid, ctx, page = await _get_or_create_session(session_id)

            if url:
                await page.goto(url, wait_until="networkidle", timeout=30000)

            filled: List[str] = []
            errors: List[Dict[str, str]] = []
            for selector, value in fields.items():
                try:
                    # Detect select elements by prefix convention
                    if selector.startswith("select#") or selector.startswith("select["):
                        real_sel = selector.replace("select", "", 1)
                        await page.select_option(real_sel, str(value))
                    else:
                        await page.fill(selector, str(value))
                    filled.append(selector)
                except Exception as fe:
                    errors.append({"selector": selector, "error": str(fe)})

            submitted = False
            if submit_selector:
                try:
                    await page.click(submit_selector)
                    submitted = True
                    await page.wait_for_timeout(500)
                except Exception as se:
                    errors.append({"selector": submit_selector, "error": str(se)})

            result: Dict[str, Any] = {
                "ok": True,
                "session_id": sid,
                "filled": filled,
                "submitted": submitted,
                "errors": errors,
                "url": page.url,
            }

            if screenshot_after:
                _ensure_dirs()
                fname = f"form_{int(time.time())}_{sid}.png"
                path = str(SCREENSHOTS_DIR / fname)
                await page.screenshot(path=path, full_page=True)
                result["screenshot_path"] = path

            return result
        except ImportError as e:
            return {"ok": False, "error": str(e)}, 501
        except Exception as e:
            logger.error(f"Form fill error: {e}")
            return {"ok": False, "error": str(e)}, 500

    # ------------------------------------------------------------------
    # PDF generation
    # ------------------------------------------------------------------
    @app.route("/api/browser/pdf", methods=["POST"])
    async def browser_pdf():
        """Generate a PDF from a URL.

        Body: {
            "url": "https://example.com",
            "format": "A4",
            "landscape": false,
            "print_background": true,
            "session_id": null
        }
        Returns: { "pdf_base64": "...", "saved_path": "..." }
        """
        from flask import request as req
        data = req.json if hasattr(req, "json") and req.json else {}

        url = data.get("url")
        session_id = data.get("session_id")
        if not url and not session_id:
            return {"error": "Provide 'url' or 'session_id'"}, 400

        try:
            sid, ctx, page = await _get_or_create_session(session_id)

            if url:
                await page.goto(url, wait_until="networkidle", timeout=30000)

            pdf_bytes = await page.pdf(
                format=data.get("format", "A4"),
                landscape=data.get("landscape", False),
                print_background=data.get("print_background", True),
                margin=data.get("margin", {
                    "top": "10mm", "bottom": "10mm",
                    "left": "10mm", "right": "10mm",
                }),
            )

            _ensure_dirs()
            fname = f"page_{int(time.time())}_{sid}.pdf"
            saved_path = str(PDFS_DIR / fname)
            with open(saved_path, "wb") as f:
                f.write(pdf_bytes)

            pdf_b64 = base64.b64encode(pdf_bytes).decode("utf-8")

            return {
                "ok": True,
                "pdf_base64": pdf_b64,
                "saved_path": saved_path,
                "session_id": sid,
                "url": page.url,
                "size_bytes": len(pdf_bytes),
            }
        except ImportError as e:
            return {"ok": False, "error": str(e)}, 501
        except Exception as e:
            logger.error(f"PDF error: {e}")
            return {"ok": False, "error": str(e)}, 500

    # ------------------------------------------------------------------
    # Accessibility checking
    # ------------------------------------------------------------------
    @app.route("/api/browser/accessibility", methods=["POST"])
    async def browser_accessibility():
        """Run accessibility checks on a URL using Playwright's accessibility tree.

        Body: { "url": "https://example.com", "session_id": null }
        """
        from flask import request as req
        data = req.json if hasattr(req, "json") and req.json else {}

        url = data.get("url")
        session_id = data.get("session_id")
        if not url and not session_id:
            return {"error": "Provide 'url' or 'session_id'"}, 400

        try:
            sid, ctx, page = await _get_or_create_session(session_id)

            if url:
                await page.goto(url, wait_until="networkidle", timeout=30000)

            # Capture the accessibility snapshot (AX tree)
            ax_tree = await page.accessibility.snapshot()

            # Run heuristic checks via JS injection
            checks_js = """
            (() => {
                const issues = [];

                // Images without alt text
                document.querySelectorAll('img').forEach(img => {
                    if (!img.alt && !img.getAttribute('aria-label') && !img.getAttribute('role')) {
                        issues.push({
                            type: 'missing_alt',
                            severity: 'error',
                            element: 'img',
                            src: img.src?.substring(0, 200) || '',
                            suggestion: 'Add alt attribute to <img> element'
                        });
                    }
                });

                // Form inputs without labels
                document.querySelectorAll('input, select, textarea').forEach(el => {
                    const id = el.id;
                    const hasLabel = id && document.querySelector(`label[for="${id}"]`);
                    const hasAriaLabel = el.getAttribute('aria-label') || el.getAttribute('aria-labelledby');
                    const hasPlaceholder = el.getAttribute('placeholder');
                    if (!hasLabel && !hasAriaLabel && el.type !== 'hidden') {
                        issues.push({
                            type: 'missing_label',
                            severity: 'warning',
                            element: el.tagName.toLowerCase(),
                            id: id || '',
                            name: el.name || '',
                            suggestion: 'Add a <label> or aria-label for this input'
                        });
                    }
                });

                // Low contrast (basic check — heading and body text)
                const contrastIssues = [];
                document.querySelectorAll('h1,h2,h3,h4,h5,h6,p,span,a,li,td,th').forEach(el => {
                    const style = window.getComputedStyle(el);
                    const color = style.color;
                    const bg = style.backgroundColor;
                    if (color === bg && color !== 'rgba(0, 0, 0, 0)') {
                        contrastIssues.push({
                            type: 'same_fg_bg',
                            severity: 'error',
                            element: el.tagName.toLowerCase(),
                            text: el.textContent?.substring(0, 60) || ''
                        });
                    }
                });
                issues.push(...contrastIssues);

                // Missing document language
                if (!document.documentElement.lang) {
                    issues.push({
                        type: 'missing_lang',
                        severity: 'warning',
                        element: 'html',
                        suggestion: 'Add lang attribute to <html> element'
                    });
                }

                // Missing page title
                if (!document.title || document.title.trim() === '') {
                    issues.push({
                        type: 'missing_title',
                        severity: 'error',
                        element: 'title',
                        suggestion: 'Add a <title> to the page'
                    });
                }

                // Skip link check
                const firstLink = document.querySelector('a');
                const hasSkipLink = firstLink && /skip/i.test(firstLink.textContent || '');
                if (!hasSkipLink) {
                    issues.push({
                        type: 'missing_skip_link',
                        severity: 'info',
                        element: 'body',
                        suggestion: 'Consider adding a "skip to content" link'
                    });
                }

                return {
                    issues: issues,
                    counts: {
                        errors: issues.filter(i => i.severity === 'error').length,
                        warnings: issues.filter(i => i.severity === 'warning').length,
                        info: issues.filter(i => i.severity === 'info').length,
                    },
                    total_elements: document.querySelectorAll('*').length
                };
            })()
            """
            check_results = await page.evaluate(checks_js)

            return {
                "ok": True,
                "session_id": sid,
                "url": page.url,
                "title": await page.title(),
                "ax_tree_root": ax_tree,
                "checks": check_results,
                "timestamp": time.time(),
            }
        except ImportError as e:
            return {"ok": False, "error": str(e)}, 501
        except Exception as e:
            logger.error(f"Accessibility check error: {e}")
            return {"ok": False, "error": str(e)}, 500

    # ------------------------------------------------------------------
    # Performance metrics (Core Web Vitals)
    # ------------------------------------------------------------------
    @app.route("/api/browser/performance", methods=["POST"])
    async def browser_performance():
        """Collect performance metrics for a URL.

        Body: { "url": "https://example.com", "session_id": null }
        Returns timing data and Core Web Vitals approximations.
        """
        from flask import request as req
        data = req.json if hasattr(req, "json") and req.json else {}

        url = data.get("url")
        session_id = data.get("session_id")
        if not url and not session_id:
            return {"error": "Provide 'url' or 'session_id'"}, 400

        try:
            sid, ctx, page = await _get_or_create_session(session_id)

            if url:
                await page.goto(url, wait_until="networkidle", timeout=60000)

            # Collect navigation timing and paint metrics
            perf_js = """
            (() => {
                const nav = performance.getEntriesByType('navigation')[0] || {};
                const paint = performance.getEntriesByType('paint') || [];

                const fpEntry = paint.find(e => e.name === 'first-paint');
                const fcpEntry = paint.find(e => e.name === 'first-contentful-paint');

                // Attempt to read LCP from PerformanceObserver buffered entries
                let lcp = null;
                try {
                    const lcpEntries = performance.getEntriesByType('largest-contentful-paint');
                    if (lcpEntries && lcpEntries.length) {
                        lcp = lcpEntries[lcpEntries.length - 1].startTime;
                    }
                } catch(e) {}

                // CLS — cumulative layout shift (approximation from buffered entries)
                let cls = 0;
                try {
                    const layoutShiftEntries = performance.getEntriesByType('layout-shift');
                    if (layoutShiftEntries) {
                        layoutShiftEntries.forEach(entry => {
                            if (!entry.hadRecentInput) {
                                cls += entry.value;
                            }
                        });
                    }
                } catch(e) {}

                return {
                    navigation: {
                        dns_ms: nav.domainLookupEnd - nav.domainLookupStart || 0,
                        connect_ms: nav.connectEnd - nav.connectStart || 0,
                        ttfb_ms: nav.responseStart - nav.requestStart || 0,
                        response_ms: nav.responseEnd - nav.responseStart || 0,
                        dom_interactive_ms: nav.domInteractive - nav.startTime || 0,
                        dom_complete_ms: nav.domComplete - nav.startTime || 0,
                        load_event_ms: nav.loadEventEnd - nav.startTime || 0,
                        transfer_size: nav.transferSize || 0,
                        encoded_body_size: nav.encodedBodySize || 0,
                        decoded_body_size: nav.decodedBodySize || 0,
                    },
                    web_vitals: {
                        first_paint_ms: fpEntry ? fpEntry.startTime : null,
                        first_contentful_paint_ms: fcpEntry ? fcpEntry.startTime : null,
                        largest_contentful_paint_ms: lcp,
                        cumulative_layout_shift: Math.round(cls * 10000) / 10000,
                    },
                    resource_summary: {
                        total_resources: performance.getEntriesByType('resource').length,
                        total_transfer_bytes: performance.getEntriesByType('resource')
                            .reduce((sum, r) => sum + (r.transferSize || 0), 0),
                    },
                    timestamp: Date.now(),
                };
            })()
            """
            metrics = await page.evaluate(perf_js)

            # Also collect element count for page weight context
            element_count = await page.evaluate("document.querySelectorAll('*').length")
            metrics["page_info"] = {
                "url": page.url,
                "title": await page.title(),
                "element_count": element_count,
            }

            return {
                "ok": True,
                "session_id": sid,
                "metrics": metrics,
            }
        except ImportError as e:
            return {"ok": False, "error": str(e)}, 501
        except Exception as e:
            logger.error(f"Performance metrics error: {e}")
            return {"ok": False, "error": str(e)}, 500

    # ------------------------------------------------------------------
    # URL accessibility / health check
    # ------------------------------------------------------------------
    @app.route("/api/browser/check-url", methods=["POST"])
    async def browser_check_url():
        """Check if a URL is accessible and return basic status.

        Body: { "url": "https://example.com", "timeout": 10000 }
        """
        from flask import request as req
        data = req.json if hasattr(req, "json") and req.json else {}

        url = data.get("url")
        if not url:
            return {"error": "Missing 'url' field"}, 400

        timeout_ms = int(data.get("timeout", 10000))

        try:
            sid, ctx, page = await _get_or_create_session(None)
            start = time.time()
            response = await page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            elapsed_ms = round((time.time() - start) * 1000, 2)
            await _close_session(sid)

            status = response.status if response else None
            ok = response.ok if response else False

            return {
                "ok": True,
                "accessible": ok,
                "status_code": status,
                "url": url,
                "final_url": page.url,
                "redirected": page.url != url,
                "elapsed_ms": elapsed_ms,
            }
        except ImportError as e:
            return {"ok": False, "error": str(e)}, 501
        except Exception as e:
            return {
                "ok": True,
                "accessible": False,
                "url": url,
                "error": str(e),
            }

    # ------------------------------------------------------------------
    # Session management — list sessions
    # ------------------------------------------------------------------
    @app.route("/api/browser/sessions", methods=["GET"])
    async def browser_sessions():
        """List active browser sessions."""
        sessions_list = []
        for sid, info in _sessions.items():
            ctx = info["context"]
            pages_info = []
            try:
                for p in ctx.pages:
                    pages_info.append({"url": p.url, "title": await p.title()})
            except Exception:
                pages_info = []

            sessions_list.append({
                "session_id": sid,
                "created_at": info["created_at"],
                "last_used": info["last_used"],
                "viewport": info["viewport"],
                "pages": pages_info,
                "page_count": len(pages_info),
            })

        return {
            "ok": True,
            "sessions": sessions_list,
            "count": len(sessions_list),
        }

    # ------------------------------------------------------------------
    # Session management — close one session
    # ------------------------------------------------------------------
    @app.route("/api/browser/sessions/<session_id>", methods=["DELETE"])
    async def browser_close_session(session_id: str):
        """Close a specific browser session."""
        closed = await _close_session(session_id)
        if not closed:
            return {"ok": False, "error": f"Session '{session_id}' not found"}, 404
        return {"ok": True, "closed": session_id}

    # ------------------------------------------------------------------
    # Session management — close all sessions
    # ------------------------------------------------------------------
    @app.route("/api/browser/sessions/all", methods=["DELETE"])
    async def browser_close_all():
        """Close all browser sessions and release resources."""
        closed_ids = list(_sessions.keys())
        for sid in closed_ids:
            await _close_session(sid)

        # Also shut down the browser instance if present
        global _pw_instance, _browser_instance
        try:
            if "_browser_instance" in globals() and _browser_instance:
                await _browser_instance.close()
                _browser_instance = None
            if "_pw_instance" in globals() and _pw_instance:
                await _pw_instance.stop()
                _pw_instance = None
        except Exception:
            pass

        return {
            "ok": True,
            "closed": closed_ids,
            "count": len(closed_ids),
        }

    logger.info("Browser automation API routes registered")

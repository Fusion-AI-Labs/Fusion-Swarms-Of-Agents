#!/usr/bin/env python3
"""
smoke_playwright_system_chromium.py
Single-file Playwright smoke test that forces use of system Chromium only.
Save to project root and run with your venv active:
  python smoke_playwright_system_chromium.py
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except Exception as e:
    print("ERROR: playwright package not importable. Activate your .venv and 'pip install playwright' (downloads skipped).")
    print("Exception:", e)
    sys.exit(2)

def which(path):
    return shutil.which(path) or (Path(path).exists() and str(Path(path))) or None

def chromium_version(chromium_bin):
    try:
        out = subprocess.check_output([chromium_bin, "--version"], stderr=subprocess.STDOUT, text=True, timeout=8)
        return out.strip()
    except Exception as e:
        return f"Failed to run '{chromium_bin} --version' -> {e}"

def main():
    # Environment expectations (you already set these)
    env_skip = os.environ.get("PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD", "")
    env_path = os.environ.get("CHROMIUM_BIN", "/usr/bin/chromium")
    env_browsers_path = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "")

    print("=== Playwright system-chromium smoke test ===")
    print(f"PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD = {env_skip!r}")
    print(f"CHROMIUM_BIN = {env_path!r}")
    print(f"PLAYWRIGHT_BROWSERS_PATH = {env_browsers_path!r}")

    chromium_resolved = which(env_path)
    if not chromium_resolved:
        print(f"\nERROR: Chromium binary not found at '{env_path}'.")
        print("Check your CHROMIUM_BIN env and install chromium via pacman if needed (e.g. sudo pacman -S chromium).")
        sys.exit(3)

    print("\nChromium binary found ->", chromium_resolved)
    print("Chromium --version ->", chromium_version(chromium_resolved))

    # Prepare output paths
    out_dir = Path.cwd() / "smoke_playwright_out"
    out_dir.mkdir(exist_ok=True)
    screenshot = out_dir / "smoke_screenshot.png"

    # Try launching Playwright using the given executable_path
    try:
        with sync_playwright() as p:
            print("\nStarting Playwright (chromium) using executable_path:", chromium_resolved)
            browser = p.chromium.launch(
                executable_path=chromium_resolved,
                headless=True,
                args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
            )
            page = browser.new_page()
            print("Navigating to https://example.com ...")
            page.goto("https://example.com", timeout=30000)
            print("Taking screenshot ->", screenshot)
            page.screenshot(path=str(screenshot))
            browser.close()
            print("\nSUCCESS: Playwright launched system Chromium and saved screenshot.")
            print("Screenshot path:", screenshot)
    except Exception as e:
        print("\nERROR: Playwright failed to launch or run with system Chromium.")
        print("Exception / traceback summary:", repr(e))
        print("\nHints:")
        print("- Ensure PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 is set in the environment or .env.")
        print("- Ensure CHROMIUM_BIN points to the actual system chromium binary (e.g. /usr/bin/chromium).")
        print("- If Chromium refuses to start, try removing '--no-sandbox' in the args (security tradeoff).")
        print("- Check that your .venv has the matching Playwright package installed.")
        sys.exit(4)

if __name__ == "__main__":
    main()

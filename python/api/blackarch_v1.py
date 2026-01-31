"""
BlackArch Linux Tool Management API — REST endpoints for browsing, searching,
installing, and running BlackArch tools.

Follows the project ``register_*_routes(app)`` pattern.
"""

import logging
import platform
import shutil

logger = logging.getLogger("blackarch_v1")

# ---------------------------------------------------------------------------
# Keyword -> tool suggestion mapping for the /suggest endpoint
# ---------------------------------------------------------------------------
_TASK_SUGGESTIONS: dict[str, list[str]] = {
    # Network / port scanning
    "scan network": ["nmap", "masscan", "zmap", "naabu"],
    "port scan": ["nmap", "masscan", "naabu", "zmap"],
    "vulnerability scan": ["nuclei", "nikto", "openvas", "nmap"],
    # Password / credential
    "crack password": ["hashcat", "john", "hydra", "medusa"],
    "brute force": ["hydra", "medusa", "ncrack", "hashcat"],
    "password recovery": ["hashcat", "john", "ophcrack"],
    # Web application
    "web vulnerability": ["nikto", "nuclei", "burpsuite", "zaproxy"],
    "web scan": ["nikto", "nuclei", "wpscan", "whatweb"],
    "directory brute": ["gobuster", "ffuf", "dirb", "wfuzz"],
    "sql injection": ["sqlmap", "commix"],
    "xss": ["xsstrike", "burpsuite", "beef-xss"],
    "wordpress": ["wpscan"],
    "joomla": ["joomscan"],
    # Forensics
    "forensic analysis": ["volatility", "autopsy", "binwalk", "sleuthkit"],
    "memory forensic": ["volatility", "bulk-extractor"],
    "disk forensic": ["autopsy", "sleuthkit", "foremost", "scalpel"],
    "file carving": ["foremost", "scalpel", "binwalk"],
    # Wireless
    "wifi hack": ["aircrack-ng", "wifite", "reaver", "fluxion"],
    "wireless audit": ["aircrack-ng", "kismet", "bettercap", "wifite"],
    "bluetooth": ["ubertooth", "bluesnarfer", "spooftooph"],
    # Recon / OSINT
    "recon": ["amass", "subfinder", "theharvester", "recon-ng", "spiderfoot"],
    "subdomain": ["amass", "subfinder", "fierce", "dnsrecon"],
    "osint": ["spiderfoot", "maltego", "theharvester", "recon-ng"],
    "dns enum": ["dnsrecon", "fierce", "amass"],
    # Exploitation
    "exploit": ["metasploit", "searchsploit", "routersploit", "commix"],
    "post exploit": ["empire", "powersploit", "mimikatz"],
    "privilege escalation": ["metasploit", "empire", "mimikatz"],
    # Reverse engineering
    "reverse engineer": ["ghidra", "radare2", "rizin", "cutter"],
    "decompile": ["ghidra", "jadx", "jd-gui", "retdec"],
    "debug": ["gdb", "strace", "ltrace", "radare2"],
    # Sniffing / MITM
    "sniff traffic": ["wireshark", "tcpdump", "tshark", "ettercap"],
    "mitm": ["mitmproxy", "ettercap", "bettercap", "arpspoof"],
    "packet capture": ["tcpdump", "wireshark", "tshark"],
    # Social engineering
    "phishing": ["gophish", "king-phisher", "evilginx2", "setoolkit"],
    "social engineer": ["setoolkit", "gophish", "king-phisher"],
    # Malware
    "malware analysis": ["yara", "clamav", "maldetect"],
    "malware detect": ["clamav", "yara", "maldetect"],
    # Mobile
    "android": ["apktool", "jadx", "frida", "drozer", "objection"],
    "ios": ["frida", "objection", "mob-sf"],
    "mobile pentest": ["frida", "objection", "drozer", "apktool"],
    # Cryptography
    "hash identify": ["hashid", "hash-identifier"],
    "decrypt": ["ciphey", "hashcat", "john"],
    "ssl test": ["sslscan", "testssl"],
    # Fuzzing
    "fuzz": ["afl", "boofuzz", "radamsa", "honggfuzz"],
    "protocol fuzz": ["boofuzz", "peach"],
    # Binary exploitation
    "binary exploit": ["pwntools", "ropgadget", "ropper", "checksec"],
    "rop chain": ["ropgadget", "ropper", "one_gadget"],
    # Active Directory / Windows
    "active directory": ["bloodhound", "crackmapexec", "impacket", "mimikatz"],
    "windows pentest": ["mimikatz", "crackmapexec", "impacket", "bloodhound"],
    # Defense / blue team
    "intrusion detection": ["snort", "suricata", "ossec"],
    "hardening": ["lynis", "fail2ban"],
    "ids": ["snort", "suricata"],
    # Tunneling
    "tunnel": ["chisel", "sshuttle", "iodine", "proxychains"],
    "pivot": ["chisel", "sshuttle", "proxychains", "socat"],
    # Automotive / IoT
    "car hack": ["can-utils", "caringcaribou"],
    "can bus": ["can-utils", "caringcaribou"],
    "drone": ["skyjack"],
    # Code audit
    "code audit": ["semgrep", "graudit", "flawfinder"],
    "static analysis": ["semgrep", "flawfinder", "graudit"],
}


def _suggest_tools(task: str) -> list[dict]:
    """Return a list of tool suggestions for a natural-language task."""
    from python.blackarch_tools import get_tool_info

    task_lower = task.lower()
    matched_tools: list[str] = []
    matched_keywords: list[str] = []

    for keyword, tools in _TASK_SUGGESTIONS.items():
        if keyword in task_lower:
            matched_keywords.append(keyword)
            for t in tools:
                if t not in matched_tools:
                    matched_tools.append(t)

    results: list[dict] = []
    for name in matched_tools:
        info = get_tool_info(name)
        if info:
            results.append(info)
        else:
            results.append({"name": name, "description": "Tool info not available", "category": "unknown"})

    return results


# ===================================================================
# Route registration
# ===================================================================

def register_blackarch_routes(app):
    """Register BlackArch tool management API routes."""

    @app.route("/api/blackarch/status", methods=["GET"])
    async def blackarch_status():
        """System status — OS info, pacman availability, repo configuration, installed count."""
        import asyncio
        from python.blackarch_tools import list_installed

        pacman_available = shutil.which("pacman") is not None

        # Check if blackarch repo is configured
        repo_configured = False
        try:
            with open("/etc/pacman.conf", "r") as f:
                repo_configured = "[blackarch]" in f.read()
        except (FileNotFoundError, PermissionError):
            pass

        installed_count = 0
        if pacman_available:
            try:
                installed = await list_installed()
                installed_count = len(installed)
            except Exception:
                pass

        return {
            "os": platform.system(),
            "os_release": platform.release(),
            "arch": platform.machine(),
            "hostname": platform.node(),
            "pacman_available": pacman_available,
            "blackarch_repo_configured": repo_configured,
            "installed_tool_count": installed_count,
        }

    @app.route("/api/blackarch/categories", methods=["GET"])
    async def blackarch_categories():
        """List all 39 categories with descriptions and estimated tool counts."""
        from python.blackarch_tools import get_categories
        cats = get_categories()
        return {"categories": cats, "count": len(cats)}

    @app.route("/api/blackarch/categories/<category>", methods=["GET"])
    async def blackarch_category_tools(category: str):
        """List featured tools in a specific category."""
        from python.blackarch_tools import get_tools_by_category
        try:
            tools = get_tools_by_category(category)
        except KeyError:
            return {"error": f"Unknown category: {category}"}, 404
        return {"category": category, "tools": tools, "count": len(tools)}

    @app.route("/api/blackarch/tools", methods=["GET"])
    async def blackarch_tools_list():
        """List all featured tools. Supports ``?q=`` for search."""
        from flask import request
        from python.blackarch_tools import search_tools, FEATURED_TOOLS

        query = request.args.get("q", "").strip()
        if query:
            results = search_tools(query)
            return {"query": query, "tools": results, "count": len(results)}

        # Return all featured tools
        all_tools: list[dict] = []
        seen: set[str] = set()
        for cat, tools in FEATURED_TOOLS.items():
            for t in tools:
                if t["name"] not in seen:
                    all_tools.append({**t, "category": cat})
                    seen.add(t["name"])
        return {"tools": all_tools, "count": len(all_tools)}

    @app.route("/api/blackarch/tools/<name>", methods=["GET"])
    async def blackarch_tool_detail(name: str):
        """Get detailed info for a specific tool."""
        from python.blackarch_tools import get_tool_info, check_installed

        info = get_tool_info(name)
        if not info:
            return {"error": f"Tool '{name}' not found in featured database"}, 404

        installed = await check_installed(name)
        return {**info, "installed": installed}

    @app.route("/api/blackarch/installed", methods=["GET"])
    async def blackarch_installed():
        """List currently installed BlackArch tools."""
        from python.blackarch_tools import list_installed
        tools = await list_installed()
        return {"installed": tools, "count": len(tools)}

    @app.route("/api/blackarch/install", methods=["POST"])
    async def blackarch_install():
        """Install a tool by name. Body: ``{"tool": "nmap"}``."""
        from flask import request
        from python.blackarch_tools import install_tool, get_tool_info

        data = request.json if hasattr(request, "json") else {}
        tool_name = (data or {}).get("tool", "").strip()
        if not tool_name:
            return {"error": "Missing 'tool' field in request body"}, 400

        info = get_tool_info(tool_name)
        result = await install_tool(tool_name)
        return {
            "tool": tool_name,
            "package": info["package"] if info else tool_name,
            **result,
        }, 200 if result["success"] else 500

    @app.route("/api/blackarch/run", methods=["POST"])
    async def blackarch_run():
        """Execute a tool. Body: ``{"tool": "nmap", "args": ["-sV", "target"], "timeout": 120}``."""
        from flask import request
        from python.blackarch_tools import run_tool, check_installed

        data = request.json if hasattr(request, "json") else {}
        tool_name = (data or {}).get("tool", "").strip()
        if not tool_name:
            return {"error": "Missing 'tool' field in request body"}, 400

        args = (data or {}).get("args", [])
        timeout = int((data or {}).get("timeout", 120))

        installed = await check_installed(tool_name)
        if not installed:
            return {"error": f"Tool '{tool_name}' is not installed"}, 404

        result = await run_tool(tool_name, args, timeout=timeout)
        return {"tool": tool_name, "args": args, **result}

    @app.route("/api/blackarch/update", methods=["POST"])
    async def blackarch_update():
        """Update BlackArch repository (pacman -Sy)."""
        from python.blackarch_tools import update_repo
        result = await update_repo()
        return result, 200 if result["success"] else 500

    @app.route("/api/blackarch/suggest", methods=["GET"])
    async def blackarch_suggest():
        """Given a task description (``?task=...``), suggest which tools to use."""
        from flask import request
        from python.blackarch_tools import get_total_tool_count

        task = request.args.get("task", "").strip()
        if not task:
            return {"error": "Missing 'task' query parameter"}, 400

        suggestions = _suggest_tools(task)
        return {
            "task": task,
            "suggestions": suggestions,
            "count": len(suggestions),
            "total_tools_available": get_total_tool_count(),
            "note": "Suggestions are based on keyword matching against featured tools. "
                    "The full BlackArch repository contains many more specialised tools.",
        }

    logger.info("Registered BlackArch routes")

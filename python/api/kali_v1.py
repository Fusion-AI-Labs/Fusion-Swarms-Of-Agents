"""
Kali Linux Tool Management API — REST endpoints for browsing, searching,
installing, and running Kali Linux tools.

Follows the project ``register_*_routes(app)`` pattern.
"""

import logging
import platform
import shutil

logger = logging.getLogger("kali_v1")

# ---------------------------------------------------------------------------
# Keyword -> tool suggestion mapping for the /suggest endpoint
# ---------------------------------------------------------------------------
_TASK_SUGGESTIONS: dict[str, list[str]] = {
    # Network / port scanning
    "scan network": ["nmap", "masscan", "legion"],
    "port scan": ["nmap", "masscan"],
    "vulnerability scan": ["nikto", "openvas", "nessus", "lynis", "nmap"],
    "host discovery": ["nmap", "amass", "fierce"],
    # Password / credential
    "crack password": ["hashcat", "john", "hydra", "medusa"],
    "brute force": ["hydra", "medusa", "ncrack", "hashcat"],
    "password recovery": ["hashcat", "john", "ophcrack"],
    "wordlist": ["cewl", "crunch", "wordlists"],
    # Web application
    "web vulnerability": ["nikto", "burpsuite", "zaproxy", "wpscan"],
    "web scan": ["nikto", "wpscan", "whatweb", "gobuster"],
    "directory brute": ["gobuster", "ffuf", "dirb", "wfuzz"],
    "sql injection": ["sqlmap", "commix", "sqlninja"],
    "xss": ["xsser", "burpsuite", "beef-xss"],
    "wordpress": ["wpscan"],
    "web fuzz": ["wfuzz", "ffuf", "gobuster"],
    "command injection": ["commix"],
    # Database
    "database": ["sqlmap", "oscanner", "mdbtools", "sqlninja"],
    "oracle": ["oscanner"],
    "sql server": ["sqlninja", "sqlmap"],
    # Forensics
    "forensic analysis": ["autopsy", "volatility", "binwalk", "sleuthkit"],
    "memory forensic": ["volatility", "bulk-extractor"],
    "disk forensic": ["autopsy", "sleuthkit", "foremost", "dc3dd"],
    "file carving": ["foremost", "binwalk", "bulk-extractor"],
    "hashing": ["hashdeep", "dc3dd"],
    # Wireless
    "wifi hack": ["aircrack-ng", "wifite", "reaver", "bully"],
    "wireless audit": ["aircrack-ng", "kismet", "wifite", "cowpatty"],
    "wps attack": ["reaver", "bully", "pixiewps"],
    "bluetooth": ["bettercap"],
    # Recon / OSINT
    "recon": ["amass", "theharvester", "recon-ng", "spiderfoot", "shodan"],
    "subdomain": ["amass", "fierce", "dnsrecon"],
    "osint": ["spiderfoot", "maltego", "theharvester", "recon-ng", "shodan"],
    "dns enum": ["dnsrecon", "fierce", "amass"],
    "web fingerprint": ["whatweb"],
    # Exploitation
    "exploit": ["metasploit-framework", "searchsploit", "armitage", "commix"],
    "payload": ["msfvenom", "metasploit-framework"],
    "browser exploit": ["beef-xss"],
    "post exploit": ["empire", "powersploit", "mimikatz", "evil-winrm"],
    "privilege escalation": ["metasploit-framework", "empire", "mimikatz"],
    # Reverse engineering
    "reverse engineer": ["ghidra", "radare2", "gdb", "objdump"],
    "decompile": ["ghidra", "apktool"],
    "debug": ["gdb", "strace", "ltrace", "radare2"],
    "android reverse": ["apktool"],
    # Sniffing / MITM
    "sniff traffic": ["wireshark", "tcpdump", "ettercap", "bettercap"],
    "mitm": ["mitmproxy", "ettercap", "bettercap", "responder"],
    "packet capture": ["tcpdump", "wireshark"],
    "arp poison": ["ettercap", "bettercap", "arpwatch"],
    "credential capture": ["responder", "ettercap"],
    # Post-exploitation
    "active directory": ["bloodhound", "crackmapexec", "impacket", "mimikatz"],
    "windows pentest": ["mimikatz", "crackmapexec", "impacket", "bloodhound", "evil-winrm"],
    "lateral movement": ["crackmapexec", "impacket", "evil-winrm", "empire"],
    "credential dump": ["mimikatz", "impacket"],
    # Social engineering
    "phishing": ["gophish", "king-phisher", "evilginx2", "setoolkit"],
    "social engineer": ["setoolkit", "gophish", "king-phisher"],
    # Reporting
    "report": ["faraday", "dradis", "pipal", "cutycapt"],
    "screenshot": ["cutycapt"],
    "password analysis": ["pipal"],
    # System / tunneling
    "tunnel": ["proxychains", "tor", "openvpn"],
    "pivot": ["proxychains", "ssh"],
    "anonymity": ["tor", "proxychains"],
    "vpn": ["openvpn"],
    "file share": ["samba", "nfs-utils"],
}


def _suggest_tools(task: str) -> list[dict]:
    """Return a list of tool suggestions for a natural-language task."""
    from python.kali_tools import get_tool_info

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

def register_kali_routes(app):
    """Register Kali Linux tool management API routes."""

    @app.route("/api/kali/status", methods=["GET"])
    async def kali_status():
        """System status — OS info, apt availability, Kali repo configuration, installed count."""
        from python.kali_tools import list_installed

        apt_available = shutil.which("apt-get") is not None

        # Check if kali repo is configured
        repo_configured = False
        try:
            with open("/etc/apt/sources.list", "r") as f:
                content = f.read()
                repo_configured = "kali" in content.lower()
        except (FileNotFoundError, PermissionError):
            pass

        # Also check sources.list.d for kali sources
        if not repo_configured:
            import glob
            try:
                for src_file in glob.glob("/etc/apt/sources.list.d/*.list"):
                    with open(src_file, "r") as f:
                        if "kali" in f.read().lower():
                            repo_configured = True
                            break
            except (FileNotFoundError, PermissionError):
                pass

        installed_count = 0
        if apt_available:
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
            "apt_available": apt_available,
            "kali_repo_configured": repo_configured,
            "installed_tool_count": installed_count,
        }

    @app.route("/api/kali/categories", methods=["GET"])
    async def kali_categories():
        """List all 14 categories with descriptions and estimated tool counts."""
        from python.kali_tools import get_categories
        cats = get_categories()
        return {"categories": cats, "count": len(cats)}

    @app.route("/api/kali/categories/<category>", methods=["GET"])
    async def kali_category_tools(category: str):
        """List featured tools in a specific category."""
        from python.kali_tools import get_tools_by_category
        try:
            tools = get_tools_by_category(category)
        except KeyError:
            return {"error": f"Unknown category: {category}"}, 404
        return {"category": category, "tools": tools, "count": len(tools)}

    @app.route("/api/kali/tools", methods=["GET"])
    async def kali_tools_list():
        """List all featured tools. Supports ``?q=`` for search."""
        from flask import request
        from python.kali_tools import search_tools, FEATURED_TOOLS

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

    @app.route("/api/kali/tools/<name>", methods=["GET"])
    async def kali_tool_detail(name: str):
        """Get detailed info for a specific tool."""
        from python.kali_tools import get_tool_info, check_installed

        info = get_tool_info(name)
        if not info:
            return {"error": f"Tool '{name}' not found in featured database"}, 404

        installed = await check_installed(name)
        return {**info, "installed": installed}

    @app.route("/api/kali/installed", methods=["GET"])
    async def kali_installed():
        """List currently installed Kali tools."""
        from python.kali_tools import list_installed
        tools = await list_installed()
        return {"installed": tools, "count": len(tools)}

    @app.route("/api/kali/install", methods=["POST"])
    async def kali_install():
        """Install a tool by name. Body: ``{"tool": "nmap"}``."""
        from flask import request
        from python.kali_tools import install_tool, get_tool_info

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

    @app.route("/api/kali/run", methods=["POST"])
    async def kali_run():
        """Execute a tool. Body: ``{"tool": "nmap", "args": ["-sV", "target"], "timeout": 120}``."""
        from flask import request
        from python.kali_tools import run_tool, check_installed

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

    @app.route("/api/kali/update", methods=["POST"])
    async def kali_update():
        """Update Kali repository (apt-get update)."""
        from python.kali_tools import update_repo
        result = await update_repo()
        return result, 200 if result["success"] else 500

    @app.route("/api/kali/suggest", methods=["GET"])
    async def kali_suggest():
        """Given a task description (``?task=...``), suggest which tools to use."""
        from flask import request
        from python.kali_tools import get_total_tool_count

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
                    "The full Kali Linux repository contains many more specialised tools.",
        }

    logger.info("Registered Kali routes")

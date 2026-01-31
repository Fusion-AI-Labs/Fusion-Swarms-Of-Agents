"""
Kali Linux Tool Database & Management Library.

Comprehensive database of Kali Linux tool categories and featured tools,
plus async helpers for installing, running, and querying tools on a
Kali Linux system via apt.
"""

import asyncio
import shutil
from typing import Optional

# ---------------------------------------------------------------------------
# Total known tool count in the Kali Linux repository
# ---------------------------------------------------------------------------
_TOTAL_TOOL_COUNT = 600

# ---------------------------------------------------------------------------
# TOOL_CATEGORIES — all 14 official Kali Linux categories
# ---------------------------------------------------------------------------
TOOL_CATEGORIES: dict[str, dict] = {
    "information-gathering": {
        "description": "Reconnaissance, OSINT, DNS enumeration, and network discovery tools",
        "tool_count_estimate": 75,
    },
    "vulnerability-analysis": {
        "description": "Vulnerability scanning, assessment, and auditing tools",
        "tool_count_estimate": 40,
    },
    "web-application-analysis": {
        "description": "Web application security testing, fuzzing, and exploitation tools",
        "tool_count_estimate": 55,
    },
    "database-assessment": {
        "description": "Database enumeration, exploitation, and auditing tools",
        "tool_count_estimate": 18,
    },
    "password-attacks": {
        "description": "Password cracking, brute-forcing, hash recovery, and wordlist tools",
        "tool_count_estimate": 60,
    },
    "wireless-attacks": {
        "description": "Wi-Fi, Bluetooth, RFID, and other wireless security testing tools",
        "tool_count_estimate": 45,
    },
    "reverse-engineering": {
        "description": "Binary analysis, disassembly, debugging, and decompilation tools",
        "tool_count_estimate": 30,
    },
    "exploitation-tools": {
        "description": "Exploit frameworks, payload generators, and attack platforms",
        "tool_count_estimate": 40,
    },
    "sniffing-spoofing": {
        "description": "Network traffic interception, packet capture, and spoofing tools",
        "tool_count_estimate": 45,
    },
    "post-exploitation": {
        "description": "Credential extraction, lateral movement, persistence, and C2 tools",
        "tool_count_estimate": 35,
    },
    "forensics": {
        "description": "Digital forensics, evidence acquisition, memory analysis, and file carving",
        "tool_count_estimate": 50,
    },
    "reporting-tools": {
        "description": "Documentation, screenshot capture, and pentest reporting tools",
        "tool_count_estimate": 15,
    },
    "social-engineering-tools": {
        "description": "Phishing frameworks, social engineering toolkits, and credential harvesting",
        "tool_count_estimate": 12,
    },
    "system-services": {
        "description": "System services, network daemons, VPN, tunneling, and connectivity tools",
        "tool_count_estimate": 80,
    },
}

# ---------------------------------------------------------------------------
# FEATURED_TOOLS — ~80 most important tools organised by category
# ---------------------------------------------------------------------------
FEATURED_TOOLS: dict[str, list[dict]] = {
    "information-gathering": [
        {"name": "nmap", "package": "nmap", "description": "Network exploration and security auditing utility"},
        {"name": "maltego", "package": "maltego", "description": "Interactive data mining and link analysis for OSINT"},
        {"name": "spiderfoot", "package": "spiderfoot", "description": "OSINT automation tool with 200+ data-source modules"},
        {"name": "recon-ng", "package": "recon-ng", "description": "Full-featured web reconnaissance framework"},
        {"name": "theharvester", "package": "theharvester", "description": "E-mail, subdomain, and name harvester (OSINT)"},
        {"name": "shodan", "package": "shodan", "description": "Command-line interface for the Shodan search engine"},
        {"name": "amass", "package": "amass", "description": "In-depth attack surface mapping and asset discovery"},
        {"name": "dnsrecon", "package": "dnsrecon", "description": "DNS enumeration and reconnaissance script"},
        {"name": "fierce", "package": "fierce", "description": "DNS reconnaissance tool for locating non-contiguous IP space"},
        {"name": "whatweb", "package": "whatweb", "description": "Next-generation web scanner that identifies technologies used by websites"},
    ],
    "vulnerability-analysis": [
        {"name": "nikto", "package": "nikto", "description": "Web server vulnerability scanner"},
        {"name": "nessus", "package": "nessus", "description": "Comprehensive vulnerability scanner by Tenable (commercial)"},
        {"name": "openvas", "package": "openvas", "description": "Full-featured open-source vulnerability scanner and management framework"},
        {"name": "legion", "package": "legion", "description": "Semi-automated network penetration testing framework"},
        {"name": "lynis", "package": "lynis", "description": "Security auditing and hardening tool for Linux systems"},
    ],
    "web-application-analysis": [
        {"name": "burpsuite", "package": "burpsuite", "description": "Integrated web application security testing platform"},
        {"name": "zaproxy", "package": "zaproxy", "description": "OWASP ZAP — integrated penetration testing proxy for web applications"},
        {"name": "wpscan", "package": "wpscan", "description": "WordPress security scanner"},
        {"name": "sqlmap", "package": "sqlmap", "description": "Automatic SQL injection and database takeover tool"},
        {"name": "dirb", "package": "dirb", "description": "Web content scanner using dictionary-based attacks"},
        {"name": "gobuster", "package": "gobuster", "description": "Fast directory/file and DNS brute-forcing tool written in Go"},
        {"name": "wfuzz", "package": "wfuzz", "description": "Flexible web application fuzzer"},
        {"name": "ffuf", "package": "ffuf", "description": "Fast web fuzzer written in Go"},
        {"name": "commix", "package": "commix", "description": "Automated OS command injection and exploitation tool"},
        {"name": "xsser", "package": "xsser", "description": "Automatic framework to detect, exploit, and report XSS vulnerabilities"},
    ],
    "database-assessment": [
        {"name": "sqlmap", "package": "sqlmap", "description": "Automatic SQL injection and database takeover tool"},
        {"name": "mdbtools", "package": "mdbtools", "description": "Utilities for reading and exporting Microsoft Access database files"},
        {"name": "oscanner", "package": "oscanner", "description": "Oracle assessment framework for scanning Oracle database servers"},
        {"name": "sqlninja", "package": "sqlninja", "description": "SQL Server injection and takeover tool"},
    ],
    "password-attacks": [
        {"name": "hashcat", "package": "hashcat", "description": "World's fastest and most advanced password recovery utility (GPU-accelerated)"},
        {"name": "john", "package": "john", "description": "John the Ripper — fast password cracker supporting hundreds of hash types"},
        {"name": "hydra", "package": "hydra", "description": "Fast and flexible online password brute-forcing tool"},
        {"name": "medusa", "package": "medusa", "description": "Speedy, massively parallel, modular login brute-forcer"},
        {"name": "ncrack", "package": "ncrack", "description": "High-speed network authentication cracking tool"},
        {"name": "ophcrack", "package": "ophcrack", "description": "Windows password cracker based on rainbow tables"},
        {"name": "cewl", "package": "cewl", "description": "Custom word-list generator that spiders a URL"},
        {"name": "crunch", "package": "crunch", "description": "Wordlist generator with configurable character sets and patterns"},
        {"name": "wordlists", "package": "wordlists", "description": "Collection of wordlists including rockyou.txt and others"},
    ],
    "wireless-attacks": [
        {"name": "aircrack-ng", "package": "aircrack-ng", "description": "Complete suite for auditing wireless networks (WEP/WPA/WPA2)"},
        {"name": "wifite", "package": "wifite", "description": "Automated wireless attack tool for WEP/WPA/WPS"},
        {"name": "kismet", "package": "kismet", "description": "Wireless network and device detector, sniffer, wardriving tool"},
        {"name": "reaver", "package": "reaver", "description": "WPS brute-force attack tool for recovering WPA/WPA2 passphrases"},
        {"name": "fern-wifi-cracker", "package": "fern-wifi-cracker", "description": "GUI-based wireless security auditing tool"},
        {"name": "bully", "package": "bully", "description": "WPS brute-force attack tool implemented in C"},
        {"name": "pixiewps", "package": "pixiewps", "description": "Offline WPS brute-force utility exploiting low/no entropy"},
        {"name": "cowpatty", "package": "cowpatty", "description": "Offline WPA/WPA2 dictionary attack tool"},
    ],
    "reverse-engineering": [
        {"name": "ghidra", "package": "ghidra", "description": "NSA software reverse engineering framework with decompiler"},
        {"name": "radare2", "package": "radare2", "description": "Portable reverse-engineering framework and command-line toolset"},
        {"name": "gdb", "package": "gdb", "description": "GNU Debugger for analysing and debugging compiled programs"},
        {"name": "objdump", "package": "binutils", "description": "Display information about object files (part of binutils)"},
        {"name": "strace", "package": "strace", "description": "System call tracer for Linux"},
        {"name": "ltrace", "package": "ltrace", "description": "Library call tracer for dynamically linked executables"},
        {"name": "ollydbg", "package": "ollydbg", "description": "32-bit assembler-level debugger for Windows binaries (via Wine)"},
        {"name": "apktool", "package": "apktool", "description": "Tool for reverse engineering Android APK files"},
    ],
    "exploitation-tools": [
        {"name": "metasploit-framework", "package": "metasploit-framework", "description": "Advanced open-source exploit development and penetration testing framework"},
        {"name": "searchsploit", "package": "exploitdb", "description": "Command-line search tool for Exploit-DB"},
        {"name": "armitage", "package": "armitage", "description": "Graphical cyber attack management tool for Metasploit"},
        {"name": "beef-xss", "package": "beef-xss", "description": "Browser Exploitation Framework for client-side attack vectors"},
        {"name": "set", "package": "set", "description": "Social-Engineer Toolkit for advanced social engineering attacks"},
        {"name": "msfvenom", "package": "metasploit-framework", "description": "Payload generator and encoder (part of Metasploit)"},
    ],
    "sniffing-spoofing": [
        {"name": "wireshark", "package": "wireshark", "description": "Network protocol analyser with rich GUI and deep inspection"},
        {"name": "tcpdump", "package": "tcpdump", "description": "Command-line packet analyser"},
        {"name": "ettercap", "package": "ettercap-text-only", "description": "Comprehensive suite for MITM attacks on LAN"},
        {"name": "bettercap", "package": "bettercap", "description": "Swiss-army knife for 802.11, BLE, IPv4/IPv6, and more"},
        {"name": "responder", "package": "responder", "description": "LLMNR/NBT-NS/MDNS poisoner and credential harvester"},
        {"name": "mitmproxy", "package": "mitmproxy", "description": "Interactive HTTPS-capable man-in-the-middle proxy"},
        {"name": "arpwatch", "package": "arpwatch", "description": "Ethernet/FDDI station activity monitor tracking ARP changes"},
    ],
    "post-exploitation": [
        {"name": "mimikatz", "package": "mimikatz", "description": "Windows credential extraction tool (pass-the-hash, Kerberos, etc.)"},
        {"name": "powersploit", "package": "powersploit", "description": "Collection of PowerShell post-exploitation modules"},
        {"name": "empire", "package": "powershell-empire", "description": "Post-exploitation and adversary emulation framework"},
        {"name": "bloodhound", "package": "bloodhound", "description": "Active Directory relationship and attack-path visualiser"},
        {"name": "crackmapexec", "package": "crackmapexec", "description": "Swiss-army knife for pentesting Windows/AD environments"},
        {"name": "impacket", "package": "python3-impacket", "description": "Collection of Python classes for working with network protocols (SMB, MSRPC, etc.)"},
        {"name": "evil-winrm", "package": "evil-winrm", "description": "WinRM shell for hacking and pentesting Windows systems"},
    ],
    "forensics": [
        {"name": "autopsy", "package": "autopsy", "description": "Digital forensics platform and graphical interface to The Sleuth Kit"},
        {"name": "binwalk", "package": "binwalk", "description": "Firmware analysis and extraction tool"},
        {"name": "foremost", "package": "foremost", "description": "File carving tool for recovering data from disk images"},
        {"name": "volatility", "package": "volatility3", "description": "Advanced memory forensics framework (v3)"},
        {"name": "sleuthkit", "package": "sleuthkit", "description": "Collection of UNIX-based command-line forensic analysis tools"},
        {"name": "dc3dd", "package": "dc3dd", "description": "Patched version of dd with forensic features including hashing"},
        {"name": "bulk-extractor", "package": "bulk-extractor", "description": "High-performance digital forensics exploitation tool"},
        {"name": "hashdeep", "package": "hashdeep", "description": "Compute and audit hash values for files recursively"},
    ],
    "reporting-tools": [
        {"name": "cutycapt", "package": "cutycapt", "description": "Utility to capture web page screenshots from the command line"},
        {"name": "faraday", "package": "faraday", "description": "Collaborative penetration testing and vulnerability management platform"},
        {"name": "pipal", "package": "pipal", "description": "Password analyser for generating statistics from password dumps"},
        {"name": "dradis", "package": "dradis-ce", "description": "Open-source collaboration and reporting framework for security teams"},
        {"name": "maltego-ce", "package": "maltego", "description": "Community edition of Maltego for visual link analysis and reporting"},
    ],
    "social-engineering-tools": [
        {"name": "setoolkit", "package": "set", "description": "Social-Engineer Toolkit (SET) for advanced social engineering attacks"},
        {"name": "gophish", "package": "gophish", "description": "Open-source phishing framework for security awareness testing"},
        {"name": "king-phisher", "package": "king-phisher", "description": "Phishing campaign toolkit with server and client components"},
        {"name": "evilginx2", "package": "evilginx2", "description": "Man-in-the-middle attack framework for phishing credentials and session cookies"},
    ],
    "system-services": [
        {"name": "ssh", "package": "openssh-server", "description": "OpenSSH server for secure remote access"},
        {"name": "openvpn", "package": "openvpn", "description": "Open-source VPN solution using SSL/TLS"},
        {"name": "powershell", "package": "powershell", "description": "Cross-platform task automation and configuration management from Microsoft"},
        {"name": "proxychains", "package": "proxychains4", "description": "Force any TCP connection to go through a proxy (SOCKS/HTTP)"},
        {"name": "tor", "package": "tor", "description": "Anonymising overlay network for TCP-based applications"},
        {"name": "nfs-utils", "package": "nfs-common", "description": "NFS client utilities for mounting remote filesystems"},
        {"name": "samba", "package": "samba", "description": "SMB/CIFS file and print server for interoperability with Windows"},
    ],
}

# ---------------------------------------------------------------------------
# Build a flat index for fast lookups: tool_name -> {category, ...tool_dict}
# ---------------------------------------------------------------------------
_TOOL_INDEX: dict[str, dict] = {}
for _cat, _tools in FEATURED_TOOLS.items():
    for _t in _tools:
        key = _t["name"].lower()
        if key not in _TOOL_INDEX:
            _TOOL_INDEX[key] = {**_t, "category": _cat}
        else:
            # Tool appears in multiple categories — record extra
            existing = _TOOL_INDEX[key]
            if "categories" not in existing:
                existing["categories"] = [existing["category"]]
            existing["categories"].append(_cat)


# ===================================================================
# Public API
# ===================================================================

def get_categories() -> list[dict]:
    """Return all 14 categories with name, description, and estimated tool count."""
    return [
        {
            "name": name,
            "description": meta["description"],
            "tool_count_estimate": meta["tool_count_estimate"],
        }
        for name, meta in TOOL_CATEGORIES.items()
    ]


def get_tools_by_category(category: str) -> list[dict]:
    """Return featured tools for a given category.

    Raises ``KeyError`` if category is unknown.
    """
    cat_lower = category.lower()
    if cat_lower not in FEATURED_TOOLS:
        raise KeyError(f"Unknown category: {category}")
    return FEATURED_TOOLS[cat_lower]


def search_tools(query: str) -> list[dict]:
    """Search tools by name or description across all categories."""
    q = query.lower()
    results: list[dict] = []
    seen: set[str] = set()
    for cat, tools in FEATURED_TOOLS.items():
        for t in tools:
            if t["name"] in seen:
                continue
            if q in t["name"].lower() or q in t["description"].lower():
                results.append({**t, "category": cat})
                seen.add(t["name"])
    return results


def get_tool_info(tool_name: str) -> Optional[dict]:
    """Get detailed info for a specific tool, or ``None`` if not found."""
    return _TOOL_INDEX.get(tool_name.lower())


async def check_installed(tool_name: str) -> bool:
    """Check if a tool is installed (via ``which`` or ``dpkg -l``)."""
    # First try `which`
    if shutil.which(tool_name):
        return True
    # Fall back to dpkg query
    info = get_tool_info(tool_name)
    pkg = info["package"] if info else tool_name
    proc = await asyncio.create_subprocess_exec(
        "dpkg", "-l", pkg,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    stdout, _ = await proc.communicate()
    if proc.returncode != 0:
        return False
    # dpkg -l returns status lines; check for "ii" (installed) status
    for line in stdout.decode(errors="replace").splitlines():
        if line.startswith("ii"):
            return True
    return False


async def install_tool(tool_name: str) -> dict:
    """Install a tool via ``apt-get install -y``.

    Returns ``{"success": bool, "output": str, "error": str}``.
    """
    info = get_tool_info(tool_name)
    pkg = info["package"] if info else tool_name
    proc = await asyncio.create_subprocess_exec(
        "sudo", "apt-get", "install", "-y", pkg,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    return {
        "success": proc.returncode == 0,
        "output": stdout.decode(errors="replace"),
        "error": stderr.decode(errors="replace"),
    }


async def run_tool(tool_name: str, args: list[str], timeout: int = 120) -> dict:
    """Execute a tool with the given arguments.

    Returns ``{"stdout": str, "stderr": str, "returncode": int}``.
    """
    try:
        proc = await asyncio.create_subprocess_exec(
            tool_name, *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        return {
            "stdout": stdout.decode(errors="replace"),
            "stderr": stderr.decode(errors="replace"),
            "returncode": proc.returncode,
        }
    except asyncio.TimeoutError:
        proc.kill()
        return {
            "stdout": "",
            "stderr": f"Process timed out after {timeout}s",
            "returncode": -1,
        }
    except FileNotFoundError:
        return {
            "stdout": "",
            "stderr": f"Tool '{tool_name}' not found on PATH",
            "returncode": -1,
        }


async def list_installed() -> list[str]:
    """List all currently installed Kali tools via dpkg with kali-tools filter."""
    # Query for all packages matching the kali-tools pattern
    proc = await asyncio.create_subprocess_exec(
        "dpkg", "-l", "kali-tools-*",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    stdout, _ = await proc.communicate()
    if proc.returncode != 0:
        # Fallback: list all installed packages that belong to kali meta-packages
        proc2 = await asyncio.create_subprocess_exec(
            "dpkg", "--get-selections",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        stdout2, _ = await proc2.communicate()
        if proc2.returncode != 0:
            return []
        tools: list[str] = []
        known_packages = {
            t["package"]
            for tools_list in FEATURED_TOOLS.values()
            for t in tools_list
        }
        for line in stdout2.decode(errors="replace").splitlines():
            parts = line.strip().split()
            if len(parts) >= 2 and parts[1] == "install" and parts[0] in known_packages:
                tools.append(parts[0])
        return sorted(set(tools))

    tools = []
    for line in stdout.decode(errors="replace").splitlines():
        if line.startswith("ii"):
            parts = line.split()
            if len(parts) >= 2:
                tools.append(parts[1])
    return sorted(set(tools))


async def update_repo() -> dict:
    """Run ``apt-get update`` to refresh the Kali repository package lists.

    Returns ``{"success": bool, "output": str, "error": str}``.
    """
    proc = await asyncio.create_subprocess_exec(
        "sudo", "apt-get", "update",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    return {
        "success": proc.returncode == 0,
        "output": stdout.decode(errors="replace"),
        "error": stderr.decode(errors="replace"),
    }


def get_total_tool_count() -> int:
    """Return the known total tool count in the Kali Linux repository."""
    return _TOTAL_TOOL_COUNT

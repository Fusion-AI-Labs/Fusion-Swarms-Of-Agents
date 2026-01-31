"""
BlackArch Linux Tool Database & Management Library.

Comprehensive database of BlackArch tool categories and featured tools,
plus async helpers for installing, running, and querying tools on a
BlackArch Linux system via pacman.
"""

import asyncio
import shutil
from typing import Optional

# ---------------------------------------------------------------------------
# Total known tool count in the BlackArch repository
# ---------------------------------------------------------------------------
_TOTAL_TOOL_COUNT = 2850

# ---------------------------------------------------------------------------
# TOOL_CATEGORIES — all 39 official BlackArch categories
# ---------------------------------------------------------------------------
TOOL_CATEGORIES: dict[str, dict] = {
    "webapp": {
        "description": "Web application analysis, exploitation, and testing tools",
        "tool_count_estimate": 310,
    },
    "scanner": {
        "description": "Network, port, and vulnerability scanners",
        "tool_count_estimate": 245,
    },
    "proxy": {
        "description": "Proxy and man-in-the-middle tools for intercepting traffic",
        "tool_count_estimate": 42,
    },
    "windows": {
        "description": "Tools targeting or running on Microsoft Windows",
        "tool_count_estimate": 55,
    },
    "dos": {
        "description": "Denial-of-service testing and stress-testing tools",
        "tool_count_estimate": 40,
    },
    "cracker": {
        "description": "Password cracking, hash brute-forcing, and credential recovery",
        "tool_count_estimate": 120,
    },
    "disassembler": {
        "description": "Binary disassembly and static analysis tools",
        "tool_count_estimate": 18,
    },
    "sniffer": {
        "description": "Network traffic sniffing and packet capture tools",
        "tool_count_estimate": 60,
    },
    "voip": {
        "description": "Voice-over-IP testing and exploitation tools",
        "tool_count_estimate": 22,
    },
    "exploitation": {
        "description": "Exploit frameworks, payload generators, and post-exploitation",
        "tool_count_estimate": 180,
    },
    "recon": {
        "description": "Reconnaissance, OSINT, and information-gathering tools",
        "tool_count_estimate": 200,
    },
    "spoof": {
        "description": "Spoofing and identity-masking tools (MAC, IP, DNS, ARP)",
        "tool_count_estimate": 35,
    },
    "forensic": {
        "description": "Digital forensics, evidence acquisition, and analysis",
        "tool_count_estimate": 95,
    },
    "networking": {
        "description": "General networking utilities, tunneling, and diagnostics",
        "tool_count_estimate": 110,
    },
    "reversing": {
        "description": "Reverse engineering, debugging, and binary analysis",
        "tool_count_estimate": 75,
    },
    "mobile": {
        "description": "Android and iOS application analysis and exploitation",
        "tool_count_estimate": 55,
    },
    "wireless": {
        "description": "Wi-Fi, Bluetooth, ZigBee, and other wireless testing tools",
        "tool_count_estimate": 80,
    },
    "radio": {
        "description": "Software-defined radio and RF analysis tools",
        "tool_count_estimate": 30,
    },
    "fuzzer": {
        "description": "Fuzz testing and automated input generation tools",
        "tool_count_estimate": 45,
    },
    "binary": {
        "description": "Binary exploitation, ROP, and memory corruption tools",
        "tool_count_estimate": 40,
    },
    "backdoor": {
        "description": "Backdoor, RAT, and persistent access tools",
        "tool_count_estimate": 50,
    },
    "social": {
        "description": "Social engineering toolkits and phishing frameworks",
        "tool_count_estimate": 30,
    },
    "automation": {
        "description": "Security automation, orchestration, and pipeline tools",
        "tool_count_estimate": 35,
    },
    "crypto": {
        "description": "Cryptographic analysis, cracking, and cipher tools",
        "tool_count_estimate": 55,
    },
    "honeypot": {
        "description": "Honeypot deployment and deception technology",
        "tool_count_estimate": 25,
    },
    "ai": {
        "description": "AI and machine-learning powered security tools",
        "tool_count_estimate": 10,
    },
    "decompiler": {
        "description": "Binary decompilation and source recovery tools",
        "tool_count_estimate": 15,
    },
    "code-audit": {
        "description": "Source code auditing and static analysis tools",
        "tool_count_estimate": 35,
    },
    "misc": {
        "description": "Miscellaneous security tools that do not fit other categories",
        "tool_count_estimate": 130,
    },
    "wordlist": {
        "description": "Wordlist generators and password dictionary tools",
        "tool_count_estimate": 25,
    },
    "bluetooth": {
        "description": "Bluetooth scanning, sniffing, and exploitation",
        "tool_count_estimate": 20,
    },
    "database": {
        "description": "Database exploitation, enumeration, and auditing",
        "tool_count_estimate": 30,
    },
    "defensive": {
        "description": "Intrusion detection, firewall management, and blue-team tools",
        "tool_count_estimate": 40,
    },
    "hardware": {
        "description": "Hardware hacking, JTAG, and embedded-device tools",
        "tool_count_estimate": 18,
    },
    "tunnel": {
        "description": "Tunneling, VPN, and covert-channel tools",
        "tool_count_estimate": 30,
    },
    "malware": {
        "description": "Malware analysis, detection, and reverse engineering",
        "tool_count_estimate": 45,
    },
    "fingerprint": {
        "description": "OS, service, and application fingerprinting tools",
        "tool_count_estimate": 28,
    },
    "automobile": {
        "description": "Vehicle security, CAN-bus analysis, and automotive hacking",
        "tool_count_estimate": 8,
    },
    "drone": {
        "description": "UAV/drone security testing and exploitation tools",
        "tool_count_estimate": 6,
    },
}

# ---------------------------------------------------------------------------
# FEATURED_TOOLS — ~100 most important tools organised by category
# ---------------------------------------------------------------------------
FEATURED_TOOLS: dict[str, list[dict]] = {
    "scanner": [
        {"name": "nmap", "package": "nmap", "description": "Network exploration and security auditing utility"},
        {"name": "masscan", "package": "masscan", "description": "Fastest Internet port scanner; SYN scan the entire Internet in 6 minutes"},
        {"name": "naabu", "package": "naabu", "description": "Fast port scanner written in Go with SYN/CONNECT scan support"},
        {"name": "zmap", "package": "zmap", "description": "Fast single-packet network scanner for Internet-wide surveys"},
        {"name": "nikto", "package": "nikto", "description": "Web server vulnerability scanner"},
        {"name": "nuclei", "package": "nuclei", "description": "Template-based vulnerability scanner with community-driven templates"},
        {"name": "openvas", "package": "openvas", "description": "Full-featured vulnerability scanner and management framework"},
    ],
    "recon": [
        {"name": "amass", "package": "amass", "description": "In-depth attack surface mapping and asset discovery"},
        {"name": "subfinder", "package": "subfinder", "description": "Fast passive subdomain enumeration tool"},
        {"name": "theharvester", "package": "theharvester", "description": "E-mail, subdomain, and name harvester (OSINT)"},
        {"name": "recon-ng", "package": "recon-ng", "description": "Full-featured web reconnaissance framework"},
        {"name": "spiderfoot", "package": "spiderfoot", "description": "OSINT automation tool with 200+ data-source modules"},
        {"name": "shodan-cli", "package": "shodan", "description": "Command-line interface for the Shodan search engine"},
        {"name": "maltego", "package": "maltego", "description": "Interactive data mining and link analysis for OSINT"},
        {"name": "fierce", "package": "fierce", "description": "DNS reconnaissance tool for locating non-contiguous IP space"},
        {"name": "dnsrecon", "package": "dnsrecon", "description": "DNS enumeration and reconnaissance script"},
    ],
    "exploitation": [
        {"name": "metasploit", "package": "metasploit", "description": "Advanced open-source exploit development and penetration testing framework"},
        {"name": "sqlmap", "package": "sqlmap", "description": "Automatic SQL injection and database takeover tool"},
        {"name": "burpsuite", "package": "burpsuite", "description": "Integrated web application security testing platform"},
        {"name": "beef-xss", "package": "beef", "description": "Browser Exploitation Framework for client-side attack vectors"},
        {"name": "exploitdb", "package": "exploitdb", "description": "Offline searchable archive of public exploits and shellcode"},
        {"name": "searchsploit", "package": "exploitdb", "description": "Command-line search tool for Exploit-DB"},
        {"name": "commix", "package": "commix", "description": "Automated OS command injection and exploitation tool"},
        {"name": "routersploit", "package": "routersploit", "description": "Exploitation framework for embedded devices and routers"},
    ],
    "wireless": [
        {"name": "aircrack-ng", "package": "aircrack-ng", "description": "Complete suite for auditing wireless networks (WEP/WPA/WPA2)"},
        {"name": "wifite", "package": "wifite", "description": "Automated wireless attack tool for WEP/WPA/WPS"},
        {"name": "kismet", "package": "kismet", "description": "Wireless network and device detector, sniffer, wardriving tool"},
        {"name": "reaver", "package": "reaver", "description": "WPS brute-force attack tool for recovering WPA/WPA2 passphrases"},
        {"name": "bettercap", "package": "bettercap", "description": "Swiss-army knife for 802.11, BLE, IPv4/IPv6, and more"},
        {"name": "fluxion", "package": "fluxion", "description": "Wireless social-engineering audit tool for WPA/WPA2"},
    ],
    "forensic": [
        {"name": "volatility", "package": "volatility3", "description": "Advanced memory forensics framework (v3)"},
        {"name": "autopsy", "package": "autopsy", "description": "Digital forensics platform and graphical interface to The Sleuth Kit"},
        {"name": "binwalk", "package": "binwalk", "description": "Firmware analysis and extraction tool"},
        {"name": "foremost", "package": "foremost", "description": "File carving tool for recovering data from disk images"},
        {"name": "sleuthkit", "package": "sleuthkit", "description": "Collection of UNIX-based command-line file and volume system forensic analysis tools"},
        {"name": "bulk-extractor", "package": "bulk-extractor", "description": "High-performance digital forensics exploitation tool"},
        {"name": "scalpel", "package": "scalpel", "description": "Fast file carver that reads a database of header/footer signatures"},
    ],
    "cracker": [
        {"name": "hashcat", "package": "hashcat", "description": "World's fastest and most advanced password recovery utility (GPU-accelerated)"},
        {"name": "john", "package": "john", "description": "John the Ripper — fast password cracker supporting hundreds of hash types"},
        {"name": "hydra", "package": "hydra", "description": "Fast and flexible online password brute-forcing tool"},
        {"name": "medusa", "package": "medusa", "description": "Speedy, massively parallel, modular login brute-forcer"},
        {"name": "ophcrack", "package": "ophcrack", "description": "Windows password cracker based on rainbow tables"},
        {"name": "ncrack", "package": "ncrack", "description": "High-speed network authentication cracking tool"},
        {"name": "thc-pptp-bruter", "package": "thc-pptp-bruter", "description": "Brute-force tool for PPTP VPN endpoints"},
    ],
    "reversing": [
        {"name": "ghidra", "package": "ghidra", "description": "NSA software reverse engineering framework with decompiler"},
        {"name": "radare2", "package": "radare2", "description": "Portable reverse-engineering framework and command-line toolset"},
        {"name": "gdb", "package": "gdb", "description": "GNU Debugger for analysing and debugging compiled programs"},
        {"name": "objdump", "package": "binutils", "description": "Display information about object files (part of binutils)"},
        {"name": "strace", "package": "strace", "description": "System call tracer for Linux"},
        {"name": "ltrace", "package": "ltrace", "description": "Library call tracer for dynamically linked executables"},
        {"name": "rizin", "package": "rizin", "description": "UNIX-like reverse-engineering framework (radare2 fork)"},
    ],
    "sniffer": [
        {"name": "wireshark", "package": "wireshark-qt", "description": "Network protocol analyser with rich GUI and deep inspection"},
        {"name": "tcpdump", "package": "tcpdump", "description": "Command-line packet analyser"},
        {"name": "ettercap", "package": "ettercap", "description": "Comprehensive suite for MITM attacks on LAN"},
        {"name": "dsniff", "package": "dsniff", "description": "Collection of tools for network auditing and penetration testing"},
        {"name": "mitmproxy", "package": "mitmproxy", "description": "Interactive HTTPS-capable man-in-the-middle proxy"},
        {"name": "tshark", "package": "wireshark-cli", "description": "Terminal-oriented version of Wireshark for deep packet inspection"},
    ],
    "social": [
        {"name": "setoolkit", "package": "social-engineer-toolkit", "description": "Social-Engineer Toolkit (SET) for advanced social engineering attacks"},
        {"name": "gophish", "package": "gophish", "description": "Open-source phishing framework for security awareness testing"},
        {"name": "king-phisher", "package": "king-phisher", "description": "Phishing campaign toolkit with server and client components"},
        {"name": "evilginx2", "package": "evilginx2", "description": "Man-in-the-middle attack framework for phishing credentials and session cookies"},
    ],
    "webapp": [
        {"name": "dirb", "package": "dirb", "description": "Web content scanner using dictionary-based attacks"},
        {"name": "dirbuster", "package": "dirbuster", "description": "Multi-threaded web application directory brute-forcer"},
        {"name": "wfuzz", "package": "wfuzz", "description": "Flexible web application fuzzer"},
        {"name": "gobuster", "package": "gobuster", "description": "Fast directory/file and DNS brute-forcing tool in Go"},
        {"name": "ffuf", "package": "ffuf", "description": "Fast web fuzzer written in Go"},
        {"name": "wpscan", "package": "wpscan", "description": "WordPress security scanner"},
        {"name": "joomscan", "package": "joomscan", "description": "Joomla vulnerability scanner"},
        {"name": "whatweb", "package": "whatweb", "description": "Next-generation web scanner that identifies technologies used by websites"},
        {"name": "xsstrike", "package": "xsstrike", "description": "Advanced XSS detection suite"},
    ],
    "networking": [
        {"name": "netcat", "package": "gnu-netcat", "description": "Networking utility for reading/writing across TCP/UDP connections"},
        {"name": "socat", "package": "socat", "description": "Multipurpose relay for bidirectional data transfer between channels"},
        {"name": "proxychains", "package": "proxychains-ng", "description": "Force any TCP connection to go through a proxy (SOCKS/HTTP)"},
        {"name": "tor", "package": "tor", "description": "Anonymising overlay network for TCP-based applications"},
        {"name": "openvpn", "package": "openvpn", "description": "Open-source VPN solution using SSL/TLS"},
        {"name": "ncat", "package": "nmap", "description": "Feature-rich networking utility (part of Nmap suite)"},
    ],
    "crypto": [
        {"name": "hashid", "package": "hashid", "description": "Identify the type of a hash"},
        {"name": "hash-identifier", "package": "hash-identifier", "description": "Software to identify different types of hashes"},
        {"name": "rsatool", "package": "rsatool", "description": "Tool for calculating RSA and generating keys from p, q, and e"},
        {"name": "ciphey", "package": "ciphey", "description": "Automatically decrypt encryptions, decode encodings, and crack hashes"},
        {"name": "sslscan", "package": "sslscan", "description": "SSL/TLS scanner that queries services for supported cipher suites"},
        {"name": "testssl", "package": "testssl.sh", "description": "Testing TLS/SSL encryption on any port"},
    ],
    "fuzzer": [
        {"name": "afl", "package": "afl", "description": "American Fuzzy Lop — coverage-guided binary fuzzer"},
        {"name": "boofuzz", "package": "boofuzz", "description": "Network protocol fuzzing framework (Sulley successor)"},
        {"name": "radamsa", "package": "radamsa", "description": "General purpose test-case mutator / fuzzer"},
        {"name": "peach", "package": "peach", "description": "Smart fuzzer capable of model-based and generational fuzzing"},
        {"name": "honggfuzz", "package": "honggfuzz", "description": "Security-oriented coverage-guided fuzzer with hardware feedback"},
    ],
    "binary": [
        {"name": "pwntools", "package": "python-pwntools", "description": "CTF and exploit-development library for Python"},
        {"name": "ropgadget", "package": "ropgadget", "description": "Search for gadgets in binaries to build ROP chains"},
        {"name": "ropper", "package": "ropper", "description": "Rop gadget and binary information tool"},
        {"name": "checksec", "package": "checksec", "description": "Check security properties of executables (RELRO, stack canary, NX, PIE)"},
        {"name": "one_gadget", "package": "one_gadget", "description": "Find one-gadget RCE in libc"},
    ],
    "database": [
        {"name": "sqlmap", "package": "sqlmap", "description": "Automatic SQL injection and database takeover tool"},
        {"name": "nosqlmap", "package": "nosqlmap", "description": "Automated NoSQL database enumeration and exploitation"},
        {"name": "mongoaudit", "package": "mongoaudit", "description": "MongoDB auditing and pen-testing tool"},
        {"name": "dbpwaudit", "package": "dbpwaudit", "description": "Database password auditor for multiple DBMS"},
    ],
    "malware": [
        {"name": "yara", "package": "yara", "description": "Pattern-matching tool for malware researchers"},
        {"name": "clamav", "package": "clamav", "description": "Open-source antivirus engine for detecting malicious threats"},
        {"name": "maldetect", "package": "maldetect", "description": "Linux malware detection scanner"},
        {"name": "pestudio", "package": "pestudio", "description": "Malware initial assessment tool for Windows PE files"},
    ],
    "defensive": [
        {"name": "snort", "package": "snort", "description": "Network intrusion detection and prevention system"},
        {"name": "suricata", "package": "suricata", "description": "High-performance IDS, IPS, and network security monitoring engine"},
        {"name": "fail2ban", "package": "fail2ban", "description": "Ban IPs that show malicious signs via log monitoring"},
        {"name": "ossec", "package": "ossec-agent", "description": "Host-based intrusion detection system (HIDS)"},
        {"name": "lynis", "package": "lynis", "description": "Security auditing and hardening tool for Linux systems"},
    ],
    "ai": [
        {"name": "ai-exploits", "package": "ai-exploits", "description": "AI/ML-powered exploit generation and vulnerability research tools"},
        {"name": "deepexploit", "package": "deepexploit", "description": "Machine-learning based automated penetration testing tool"},
    ],
    "mobile": [
        {"name": "apktool", "package": "apktool", "description": "Tool for reverse engineering Android APK files"},
        {"name": "jadx", "package": "jadx", "description": "Dex to Java decompiler for Android applications"},
        {"name": "frida", "package": "frida", "description": "Dynamic instrumentation toolkit for developers and security researchers"},
        {"name": "objection", "package": "objection", "description": "Runtime mobile exploration toolkit powered by Frida"},
        {"name": "drozer", "package": "drozer", "description": "Android security testing framework"},
        {"name": "mob-sf", "package": "mobsf", "description": "Mobile Security Framework — automated pen-testing for Android/iOS"},
    ],
    "proxy": [
        {"name": "burpsuite", "package": "burpsuite", "description": "Integrated platform for web application security testing"},
        {"name": "zaproxy", "package": "zaproxy", "description": "OWASP ZAP — integrated penetration testing proxy"},
        {"name": "mitmproxy", "package": "mitmproxy", "description": "Interactive HTTPS-capable MITM proxy"},
    ],
    "spoof": [
        {"name": "macchanger", "package": "macchanger", "description": "Utility for manipulating the MAC address of network interfaces"},
        {"name": "arpspoof", "package": "dsniff", "description": "ARP spoofing tool (part of dsniff suite)"},
        {"name": "dnschef", "package": "dnschef", "description": "Highly configurable DNS proxy for penetration testing"},
    ],
    "backdoor": [
        {"name": "weevely", "package": "weevely", "description": "Weaponised web shell for post-exploitation"},
        {"name": "powersploit", "package": "powersploit", "description": "Collection of PowerShell post-exploitation modules"},
        {"name": "empire", "package": "powershell-empire", "description": "Post-exploitation and adversary emulation framework"},
    ],
    "dos": [
        {"name": "slowloris", "package": "slowloris", "description": "Low-bandwidth HTTP denial-of-service tool"},
        {"name": "hping", "package": "hping", "description": "Network tool for crafting TCP/IP packets and firewall testing"},
        {"name": "goldeneye", "package": "goldeneye", "description": "HTTP DoS test tool using KeepAlive and caching tricks"},
    ],
    "honeypot": [
        {"name": "cowrie", "package": "cowrie", "description": "Medium-interaction SSH and Telnet honeypot"},
        {"name": "dionaea", "package": "dionaea", "description": "Low-interaction honeypot for trapping malware"},
        {"name": "honeyd", "package": "honeyd", "description": "Small daemon that creates virtual hosts on a network"},
    ],
    "wordlist": [
        {"name": "crunch", "package": "crunch", "description": "Wordlist generator with configurable character sets and patterns"},
        {"name": "cewl", "package": "cewl", "description": "Custom word-list generator that spiders a URL"},
        {"name": "seclists", "package": "seclists", "description": "Collection of username, password, URL, and fuzzing wordlists"},
    ],
    "bluetooth": [
        {"name": "bluesnarfer", "package": "bluesnarfer", "description": "Bluetooth attack tool for reading phonebook entries"},
        {"name": "spooftooph", "package": "spooftooph", "description": "Bluetooth device spoofing tool"},
        {"name": "ubertooth", "package": "ubertooth", "description": "Open-source Bluetooth test tool and firmware"},
    ],
    "hardware": [
        {"name": "flashrom", "package": "flashrom", "description": "Utility for reading, writing, erasing, and verifying flash chips"},
        {"name": "openocd", "package": "openocd", "description": "Open On-Chip Debugger for embedded JTAG debugging"},
    ],
    "tunnel": [
        {"name": "chisel", "package": "chisel", "description": "Fast TCP/UDP tunnel over HTTP secured via SSH"},
        {"name": "sshuttle", "package": "sshuttle", "description": "Transparent proxy meets VPN meets SSH tunnel"},
        {"name": "iodine", "package": "iodine", "description": "Tunnel IPv4 data through a DNS server"},
    ],
    "fingerprint": [
        {"name": "p0f", "package": "p0f", "description": "Passive OS fingerprinting tool"},
        {"name": "httprint", "package": "httprint", "description": "Web server fingerprinting tool using signature analysis"},
        {"name": "fpdns", "package": "fpdns", "description": "Fingerprint DNS servers to determine software and version"},
    ],
    "automobile": [
        {"name": "can-utils", "package": "can-utils", "description": "Linux-CAN / SocketCAN userspace utilities for CAN-bus analysis"},
        {"name": "caringcaribou", "package": "caringcaribou", "description": "Automotive security exploration tool for CAN-bus protocols"},
    ],
    "drone": [
        {"name": "skyjack", "package": "skyjack", "description": "Drone hacking tool that takes over Parrot drones in flight"},
    ],
    "decompiler": [
        {"name": "ghidra", "package": "ghidra", "description": "NSA software reverse-engineering framework with built-in decompiler"},
        {"name": "jd-gui", "package": "jd-gui", "description": "Standalone graphical Java decompiler"},
        {"name": "retdec", "package": "retdec", "description": "Machine-code decompiler based on LLVM"},
    ],
    "code-audit": [
        {"name": "semgrep", "package": "semgrep", "description": "Lightweight static analysis tool for finding bugs and enforcing code standards"},
        {"name": "graudit", "package": "graudit", "description": "Simple script and signature-based source code auditing tool"},
        {"name": "flawfinder", "package": "flawfinder", "description": "Examines C/C++ source code for security weaknesses"},
    ],
    "automation": [
        {"name": "interlace", "package": "interlace", "description": "Turn single-threaded tools into fast, multi-threaded tools with parallel execution"},
        {"name": "axiom", "package": "axiom", "description": "Dynamic infrastructure framework for offensive security"},
    ],
    "voip": [
        {"name": "sipvicious", "package": "sipvicious", "description": "Set of tools for auditing SIP-based VoIP systems"},
        {"name": "ohrwurm", "package": "ohrwurm", "description": "Simple RTP fuzzer"},
    ],
    "radio": [
        {"name": "gnuradio", "package": "gnuradio", "description": "Software-defined radio toolkit for signal-processing applications"},
        {"name": "gqrx", "package": "gqrx", "description": "SDR receiver powered by GNU Radio and Qt"},
        {"name": "hackrf", "package": "hackrf", "description": "HackRF One open-source SDR platform tools"},
    ],
    "windows": [
        {"name": "mimikatz", "package": "mimikatz", "description": "Windows credential extraction tool (pass-the-hash, Kerberos, etc.)"},
        {"name": "crackmapexec", "package": "crackmapexec", "description": "Swiss-army knife for pentesting Windows/AD environments"},
        {"name": "impacket", "package": "impacket", "description": "Collection of Python classes for working with network protocols (SMB, MSRPC, etc.)"},
        {"name": "bloodhound", "package": "bloodhound", "description": "Active Directory relationship and attack-path visualiser"},
    ],
    "disassembler": [
        {"name": "capstone", "package": "capstone", "description": "Lightweight multi-platform disassembly framework"},
        {"name": "cutter", "package": "cutter", "description": "Reverse engineering platform powered by rizin/Ghidra decompiler"},
    ],
    "misc": [
        {"name": "cyberchef", "package": "cyberchef", "description": "Web app for encryption, encoding, compression, and data analysis"},
        {"name": "seclists", "package": "seclists", "description": "Collection of lists used during security assessments"},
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
    """Return all 39 categories with name, description, and estimated tool count."""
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
    """Check if a tool is installed (via ``which`` or ``pacman -Q``)."""
    # First try `which`
    if shutil.which(tool_name):
        return True
    # Fall back to pacman query
    info = get_tool_info(tool_name)
    pkg = info["package"] if info else tool_name
    proc = await asyncio.create_subprocess_exec(
        "pacman", "-Q", pkg,
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    )
    await proc.wait()
    return proc.returncode == 0


async def install_tool(tool_name: str) -> dict:
    """Install a tool via ``pacman -S --noconfirm``.

    Returns ``{"success": bool, "output": str, "error": str}``.
    """
    info = get_tool_info(tool_name)
    pkg = info["package"] if info else tool_name
    proc = await asyncio.create_subprocess_exec(
        "sudo", "pacman", "-S", "--noconfirm", pkg,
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
    """List all currently installed BlackArch tools via pacman group query."""
    proc = await asyncio.create_subprocess_exec(
        "pacman", "-Qg", "blackarch",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    stdout, _ = await proc.communicate()
    if proc.returncode != 0:
        return []
    tools: list[str] = []
    for line in stdout.decode(errors="replace").splitlines():
        parts = line.strip().split()
        if len(parts) >= 2:
            tools.append(parts[1])
    return sorted(set(tools))


async def update_repo() -> dict:
    """Run ``pacman -Sy`` to synchronise the BlackArch repository.

    Returns ``{"success": bool, "output": str, "error": str}``.
    """
    proc = await asyncio.create_subprocess_exec(
        "sudo", "pacman", "-Sy",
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
    """Return the known total tool count in the BlackArch repository."""
    return _TOTAL_TOOL_COUNT

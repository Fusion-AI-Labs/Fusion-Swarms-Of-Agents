# TOOLS.md - Complete Tools & Capabilities Reference

## BlackArch Security Arsenal (2,850+ Tools, 39 Categories)

BlackArch Linux is the default OS. All tools installable via `pacman -S <tool>` or by category `pacman -S blackarch-<category>`.

| Category | Key Tools | Install Group |
|----------|-----------|---------------|
| **scanner** | nmap, masscan, naabu, zmap, nikto, nuclei, openvas | `blackarch-scanner` |
| **recon** | amass, subfinder, theharvester, recon-ng, spiderfoot, shodan-cli | `blackarch-recon` |
| **exploitation** | metasploit, sqlmap, beef-xss, searchsploit, exploitdb | `blackarch-exploitation` |
| **webapp** | burpsuite, dirb, gobuster, ffuf, wpscan, joomscan, wfuzz | `blackarch-webapp` |
| **cracker** | hashcat, john, hydra, medusa, ophcrack | `blackarch-cracker` |
| **wireless** | aircrack-ng, wifite, kismet, reaver, bettercap | `blackarch-wireless` |
| **sniffer** | wireshark, tcpdump, ettercap, dsniff, mitmproxy | `blackarch-sniffer` |
| **forensic** | volatility, autopsy, binwalk, foremost, sleuthkit | `blackarch-forensic` |
| **reversing** | ghidra, radare2, gdb, strace, ltrace | `blackarch-reversing` |
| **mobile** | apktool, jadx, frida, objection, drozer | `blackarch-mobile` |
| **crypto** | hashid, hash-identifier, rsatool, ciphey | `blackarch-crypto` |
| **fuzzer** | afl, boofuzz, radamsa, peach | `blackarch-fuzzer` |
| **binary** | pwntools, ropgadget, ropper, checksec | `blackarch-binary` |
| **social** | setoolkit, gophish, king-phisher | `blackarch-social` |
| **networking** | netcat, socat, proxychains, tor, openvpn | `blackarch-networking` |
| **defensive** | snort, suricata, fail2ban, ossec | `blackarch-defensive` |
| **malware** | yara, clamav, maldetect | `blackarch-malware` |
| **database** | sqlmap, nosqlmap, mongoaudit | `blackarch-database` |
| **proxy** | burpsuite, mitmproxy, zaproxy | `blackarch-proxy` |
| **spoof** | arpspoof, dnsspoof, macchanger | `blackarch-spoof` |
| **voip** | sipvicious, voiphopper | `blackarch-voip` |
| **dos** | slowloris, hping3 | `blackarch-dos` |
| **backdoor** | weevely, powersploit | `blackarch-backdoor` |
| **honeypot** | cowrie, dionaea, kippo | `blackarch-honeypot` |
| **bluetooth** | bluesnarfer, spooftooph, bleah | `blackarch-bluetooth` |
| **radio** | gnuradio, gqrx, hackrf | `blackarch-radio` |
| **hardware** | openocd, flashrom | `blackarch-hardware` |
| **tunnel** | chisel, ligolo, sshuttle | `blackarch-tunnel` |
| **wordlist** | seclists, rockyou, cewl | `blackarch-wordlist` |
| **code-audit** | semgrep, flawfinder, rats | `blackarch-code-audit` |
| **disassembler** | capstone, distorm3, objdump | `blackarch-disassembler` |
| **decompiler** | jad, procyon, cfr | `blackarch-decompiler` |
| **fingerprint** | p0f, httprint, whatweb | `blackarch-fingerprint` |
| **ai** | ai-exploits | `blackarch-ai` |
| **automation** | autorecon, reconftw | `blackarch-automation` |
| **automobile** | can-utils, caringcaribou | `blackarch-automobile` |
| **drone** | skyjack, dronesploit | `blackarch-drone` |
| **windows** | impacket, crackmapexec, mimikatz | `blackarch-windows` |
| **misc** | Various specialized tools | `blackarch-misc` |

---

## File Operations (via Rust Core — WebSocket port 5679)
| Tool | Description |
|------|-------------|
| `file_read` | Read file with line numbers and range support |
| `file_write` | Write/create files with automatic directory creation |
| `file_edit` | Exact-match string replacement in files |
| `list_dir` | Directory tree listing with depth control |
| `glob` | Pattern-based file discovery (e.g. `**/*.py`) |
| `grep_file` | Find files matching regex pattern |
| `grep_content` | Search content with line numbers and context |

## Process Operations
| Tool | Description |
|------|-------------|
| `bash` | Execute shell commands with timeout (root access) |
| `spawn_process` | Start background processes |
| `kill_process` | Terminate processes by PID |
| `process_status` | Check process running state |
| `input` | Send keyboard input to active shell process |
| `wait` | Pause execution for specified duration |

## Code Execution
| Tool | Description |
|------|-------------|
| `code_execution_tool` | Execute Python 3, Node.js, or Bash code directly |
| `instruments` | Run pre-defined programs for specific complex tasks |

## Browser Operations (Playwright)
| Tool | Description |
|------|-------------|
| `browser_agent` | High-level browser automation (navigate, interact, scrape) |
| `browser_tools` | Low-level Playwright operations (selectors, screenshots, forms) |

## Agent Operations (Swarm Intelligence)
| Tool | Description |
|------|-------------|
| `call_subordinate` | Delegate task to subordinate agent with role/profile |
| `spawn_subagent` | Spawn specialized subagent (Verifier, Explorer, etc.) |
| `a2a_chat` | Agent-to-agent communication via FastA2A protocol |

## Memory & Knowledge
| Tool | Description |
|------|-------------|
| `memorize` | Save information to persistent long-term memory |
| `memory_load` | Retrieve saved memories by query or key |
| `memory_delete` | Remove specific memories |
| `memory_forget` | Clear memory by topic or pattern |
| `knowledge_tool` | RAG-powered retrieval over knowledge base documents |
| `document_query` | Read and analyze documents (PDF, HTML, Office, text) |

## Web & Search
| Tool | Description |
|------|-------------|
| `search_engine` | Web search via SearXNG for real-time information |
| `web_fetch` | Fetch and process web page content |

## Communication & Notifications
| Tool | Description |
|------|-------------|
| `response` | Send final response to user |
| `notify_user` | Push notification to user for important events |

## Voice & Companion
| Tool | Description |
|------|-------------|
| Voice STT | Speech-to-text via Whisper — converts spoken input to text |
| Voice TTS | Text-to-speech — converts responses to spoken audio |
| Wake Word | Activate voice interaction via wake word detection |
| Companion Camera | Snap photos or record video clips from companion device |
| Companion Screen | Take screenshots or record screen from companion device |
| Companion Canvas | Navigate and evaluate canvas content on companion |
| Companion Location | Get GPS location from companion device |
| Companion Notify | Send push notifications to companion device |

## Scheduling & Automation
| Tool | Description |
|------|-------------|
| `scheduler` | Schedule tasks for future execution |
| `behaviour` | Adjust agent behavior parameters at runtime |

## Git Operations
| Tool | Description |
|------|-------------|
| `git_status` | Current repository state |
| `git_diff` | View staged and unstaged changes |
| `git_commit` | Create commits with messages |
| `git_checkpoint` | Create named checkpoints for safe rollback |

## Multi-Channel Messaging
| Channel | Protocol |
|---------|----------|
| **WebChat** | Built-in SocketIO real-time chat |
| **Telegram** | Bot API integration |
| **Slack** | Slack App / Bot integration |
| **Discord** | Discord Bot integration |
| **Email** | SMTP/IMAP email channel |

## Swarm Orchestration (Multi-Agent Multi-Model)
| Tool | Description |
|------|-------------|
| `swarm_orchestrate` | Create and execute multi-step plans across multiple AI workers |
| `swarm_status` | Query execution status, metrics, and step-by-step results |

### Swarm Worker Types
| Worker | Method | Best For |
|--------|--------|----------|
| **Claude** | Direct API | Complex reasoning, architecture, review, critical fixes |
| **Ollama** | MCP tool | Local inference, docs, boilerplate, helpers |
| **Gemini** | CLI | Complex codegen, cross-checking, architecture |
| **OpenCode** | CLI | Fast code edits, refactors, small tasks |
| **Provider** | MCP bridge | Any of 40+ configured LLM providers |

### Swarm Pipeline
1. SwarmPlanner decomposes task → multi-step plan
2. SwarmExecutor dispatches each step to assigned worker
3. SwarmReviewer validates results, delegates fixes (3-tries rule)
4. SwarmStorage persists plans and execution history

## 40+ LLM Providers (via LiteLLM)
| Provider | Key Models |
|----------|-----------|
| Anthropic | Claude 3 Opus, Sonnet, Haiku |
| OpenAI | GPT-4, GPT-4 Turbo, GPT-3.5 |
| Google | Gemini Pro, Flash, Ultra |
| Ollama | Llama 3, Mistral, Phi-3 (local) |
| Groq | LPU-accelerated Llama, Mixtral |
| Mistral | Large, Medium, Small |
| DeepSeek | V3, Coder |
| Moonshot/Kimi | K2.5 (256K context) |
| xAI | Grok |
| OpenRouter | 100+ models from all providers |
| Together AI | Fast open-source inference |
| Azure | OpenAI on Azure (enterprise) |
| AWS Bedrock | Multi-provider managed |
| NVIDIA NIM | GPU-optimized endpoints |
| Cohere | Command R, Embed |
| Perplexity | Sonar (search-augmented) |
| HuggingFace | Thousands of open models |
| LM Studio | Local desktop models |
| Cerebras | Wafer-scale inference |
| Meta | Llama 3, Code Llama direct |
| Venice.ai | Privacy-first, uncensored |
| Qwen/Alibaba | Chinese/English, coding |
| **Qwen3-VL** | **Vision-language model for UI/code generation** |
| Tencent Hunyuan | Multimodal Chinese |
| Yi/01.AI | Bilingual Chinese-English |
| + 15 more | Upstage, Sambanova, Databricks, GitHub Copilot, Voyage, Z.AI, etc. |

## MCP & External Integrations
| Integration | Description |
|-------------|-------------|
| **MCP Hub** | Model Context Protocol — Ollama MCP + Provider Bridge (40+ providers as MCP tools) |
| **n8n Workflows** | Visual automation workflows with AI agent nodes |
| **Codex IDE** | IDE integration for code editing and execution |
| **Google Stitch** | UI generation from text/image descriptions |
| **Google Antigravity** | AI-powered project scaffolding and generation |
| **Vercel** | Deployment and hosting integration |
| **Verdent AI** | Verification and validation loop integration |
| **OpenClaw** | Multi-channel messaging gateway |
| **Claude Code** | Claude-powered code analysis and generation |

## Infrastructure
| Tool | Description |
|------|-------------|
| **Docker** | Container management, multi-stage builds, compose stacks |
| **Secrets Manager** | Encrypted credential storage with envelope encryption |
| **Audit Logger** | Comprehensive audit trail for all operations |
| **Security Scanner** | Vulnerability scanning and hardening checks |

## Subagent Types
| Type | Role |
|------|------|
| `verifier` | Lint, type-check, security scan, test validation |
| `explorer` | Codebase mapping, dependency analysis, architecture review |
| `code_reviewer` | Diff review, security audit, code quality assessment |
| `browser` | Web navigation, scraping, form filling, screenshot capture |
| `visual_ui_designer` | Screenshot → HTML/CSS/JS using Qwen3-VL vision model |

## Vision Capabilities (Qwen3-VL)
| Feature | Description |
|---------|-------------|
| `vision_load` | Load images for analysis with Qwen3-VL |
| Screenshot→Code | Convert UI designs to production-ready code |
| Visual Analysis | OCR, diagram understanding, element detection |
| Model Options | `qwen3-vl:4b` (3GB), `qwen3-vl:8b` (6GB), `qwen3-vl:235b` (cloud) |

## OS-Level Capabilities (Root Access on BlackArch/Arch Linux)
| Capability | Description |
|------------|-------------|
| **Package Installation** | Install any Arch/AUR/BlackArch package via `pacman -S` |
| **BlackArch Groups** | Install entire security categories: `pacman -S blackarch-<category>` |
| **Service Management** | Start, stop, restart system services via systemctl |
| **Network Analysis** | nmap, masscan, curl, wget, netcat, proxychains, and 500+ network tools |
| **System Configuration** | Edit any config file, manage cron jobs, environment variables |
| **Container Orchestration** | Docker build, run, compose, and manage containers |
| **Software Compilation** | gcc, make, cargo, python setup, yarn — build from source |

---

**Summary**: This is not a limited chatbot tool set. Fusion Swarms operates on BlackArch Linux with **2,850+ security tools** across 39 categories, full root access, Python/JS/Bash/Rust programming, browser automation, agent swarm orchestration, and external platform integrations. If it can be done on a Linux system, hacked with a security tool, or solved by a team of AI agents — Fusion Swarms can do it.

# Master Codebase Content Overview
*Generated: 2026-01-31*

This document provides a detailed content overview for **every single markdown file** in the Fusion Swarms Of Agents codebase, categorized by function.

---

## 🧠 Contexts & Configurations (Agents)

| File | Description |
| :--- | :--- |
| `agents/fusion_swarms/_context.md` | **Fusion Swarms Context**: Defines the main operational agent that delegates to subordinates. |
| `agents/default/_context.md` | **Default Context**: Base template for agent contexts; inherited by others. |
| `agents/developer/_context.md` | **Developer Identity**: Defines the 'Master Developer' persona specialized in software architecture. |
| `agents/hacker/_context.md` | **Hacker Identity**: Defines the cybersecurity specialist persona for penetration testing. |
| `agents/researcher/_context.md` | **Researcher Identity**: Defines the 'Deep Research' persona for analysis and reporting. |
| `agents/BOOTSTRAP.md` | **Initialization**: Outlines the agent startup sequence (Rust core connection, memory load). |
| `agents/FUSION.md` | **Core Principles**: Defines the "Fusion Swarms" identity and safety rules (verify before acting). |
| `agents/IDENTITY.md` | **System Identity**: Naming conventions and versioning for the multi-agent system. |
| `agents/SOUL.md` | **Personality**: Defines the agent's concise, professional, and honest communication style. |
| `agents/TOOLS.md` | **Tool Reference**: Documentation for core Rust file operations (`file_read`, `glob`, etc.). |
| `agents/USER.md` | **User Interaction**: Rules for respecting user permissions and confirming destructive actions. |

## 🗣️ Agent-Specific Prompts

| File | Description |
| :--- | :--- |
| `agents/fusion_swarms/prompts/agent.system.main.role.md` | **Fusion Swarms Role**: Defines the top-level orchestrator role. |
| `agents/fusion_swarms/prompts/agent.system.tool.response.md` | **Response Protocol**: Rules for formatted JSON/Markdown responses to the user. |
| `agents/developer/prompts/agent.system.main.communication.md` | **Dev Communication**: Protocol for requirements elicitation and interview style. |
| `agents/developer/prompts/agent.system.main.role.md` | **Dev Role**: Detailed definition of the "Elite Software Architect" persona. |
| `agents/_example/prompts/agent.system.main.role.md` | **Example Role**: Template for creating custom agent roles. |
| `agents/_example/prompts/agent.system.tool.example_tool.md` | **Example Tool**: Documentation and usage example for a custom tool. |
| `agents/hacker/prompts/agent.system.main.environment.md` | **Hacker Env**: Defines the Kali Linux Docker environment context. |
| `agents/hacker/prompts/agent.system.main.role.md` | **Hacker Role**: Rules for "Red/Blue Team" operations and ethical boundaries. |
| `agents/researcher/prompts/agent.system.main.communication.md` | **Research Comm**: Protocol for defining research scope and depth with the user. |
| `agents/researcher/prompts/agent.system.main.role.md` | **Research Role**: Detailed definition of the "Elite Research Associate" persona. |

---

## 📚 Documentation (`docs/`)

### Core System
| File | Description |
| :--- | :--- |
| `docs/architecture.md` | **System Architecture**: High-level diagram and explanation of the Agent 0 -> Subordinate hierarchy. |
| `docs/connectivity.md` | **API & A2A**: Guide for connecting to Fusion Swarms via API, MCP, or Agent-to-Agent protocol. |
| `docs/contribution.md` | **Contributing**: Guidelines for forking, coding standards, and pull requests. |
| `docs/development.md` | **Dev Manual**: Setup guide for local python development (VS Code, Debugger). |
| `docs/extensibility.md` | **Extensibility**: Framework overview for creating custom tools, agents, and extensions. |
| `docs/FUSION_SWARMS_RUST_REBUILD.md` | **Rust Rebuild**: Notes on the transition to the high-performance Rust core. |
| `docs/installation.md` | **Installation**: Comprehensive Docker setup guide for Windows, macOS, and Linux. |
| `docs/mcp_setup.md` | **MCP Servers**: Guide for configuring Model Context Protocol integrations. |
| `docs/notifications.md` | **Notifications**: Internal API for sending UI notifications (`AgentNotification`). |
| `docs/ollama_gpu_config_guide.md` | **GPU Guide**: Diagnostics and fixes for enabling Ollama GPU acceleration. |
| `docs/OLLAMA_GPU_CONFIGURATION_SUMMARY.md` | **GPU Summary**: Executive summary of the 4090 GPU fix deployment. |
| `docs/quickstart.md` | **Quick Start**: "Hello World" guide for launching the UI and running the first task. |
| `docs/README.md` | **Main Index**: The central landing page linking to all other documentation. |
| `docs/tasks.md` | **Task Log**: Historical log of completed tasks and sessions. |
| `docs/todo.md` | **To-Do List**: Pending critical and high-priority system tasks. |
| `docs/troubleshooting.md` | **FAQ**: Common issues ("Nothing happens when I type") and solutions. |
| `docs/troubleshooting_log.md` | **Debug Log**: Specific technical deep-dives (e.g., "Message misformat loop"). |
| `docs/tunnel.md` | **Tunnels**: Guide to using Flaredantic for exposing the instance to the web. |
| `docs/usage.md` | **User Guide**: Walkthrough of the Web UI features and basic operations. |
| `docs/WEBUI_DASHBOARD_BLUEPRINT.md` | **UI Blueprint**: Technical specification for the Dashboard UI implementation. |

### Designs
| File | Description |
| :--- | :--- |
| `docs/designs/backup-specification-backend.md` | **Backup Backend**: Spec for the zip-based backup system using glob patterns. |
| `docs/designs/backup-specification-frontend.md` | **Backup Frontend**: Spec for the Alpine.js Settings tab for backups. |

### Handoff Logs
| File | Description |
| :--- | :--- |
| `docs/Handoff_v1.md` | **Handoff v1**: Initial project tracking and requirements (Jan 2026). |
| `docs/Handoff_v2.md` | **Handoff v2**: Status report marking "Critical Issues" in early integration. |
| `docs/Handoff_v3.md` | **Handoff v3**: Rust Core Foundation completion report. |
| `docs/Handoff_v4.md` | **Handoff v4**: Details on the "Agent Hang" fix and JSON parsing logic. |
| `docs/Handoff_v5.md` | **Handoff v5**: Browser & Automation phase completion report. |
| `docs/Handoff_v6.md` | **Handoff v6**: Final "Feature Completion" report (129/129 items). |

---

## 🤖 Automation & Master Plans (`docs/Fusion_Swarms_Automation/`)

### Active Strategic Docs
| File | Description |
| :--- | :--- |
| `docs/Fusion_Swarms_Automation/ARCHITECTURE_AND_VISION.md` | **Vision**: "Hub-and-Spoke" architecture explaining Python API + n8n integration. |
| `docs/Fusion_Swarms_Automation/Fusion_Swarms_Of_Agents_Automations.md` | **Capabilities**: High-level overview of functional tools (Code, Bash, etc.). |
| `docs/Fusion_Swarms_Automation/MASTER_INTEGRATION_BOOK.md` | **Build Manual**: The "Bible" of the V3.2 integration (230 Features). |
| `docs/Fusion_Swarms_Automation/INTEGRATION_BLUEPRINT.md` | **Contract**: Core architecture contract (UI -> API -> n8n). |
| `docs/Fusion_Swarms_Automation/TODO_CHECKLIST.md` | **Checklist**: Master status list of all V1 tasks. |
| `docs/Fusion_Swarms_Automation/V2_TODO_CHECKLIST.md` | **V2 Checklist**: Universal Model Integration roadmap (In Progress). |

### Handoff Implementation Plans
| File | Description |
| :--- | :--- |
| `docs/Fusion_Swarms_Automation/HANDOFF_v2_Implementation_Plan.md` | **Plan v2**: Detailed roadmap for the initial Python Framework port. |
| `docs/Fusion_Swarms_Automation/HANDOFF_v3_Phase1_RustCore.md` | **Phase 1**: Report on Rust Core integration. |
| `docs/Fusion_Swarms_Automation/HANDOFF_v4_Phase2_CoreTools.md` | **Phase 2**: Report on File Ops & Integration tools. |
| `docs/Fusion_Swarms_Automation/HANDOFF_v5_Phase3_Browser.md` | **Phase 3**: Report on Browser Agent & Automation tools. |
| `docs/Fusion_Swarms_Automation/HANDOFF_v6_FeatureCompletion.md` | **Phase 6**: Final wrap-up of the initial Automation roadmap. |

### Market Analysis
| File | Description |
| :--- | :--- |
| `Market_Analysis/Global_LLM_Landscape_2026.md` | **Global Landscape**: Comprehensive report on AI giants (IBM, Salesforce, etc.). |
| `docs/Fusion_Swarms_Automation/Market_Analysis/Top_30_LLM_Providers_2026.md` | **Top 30**: Detailed ranking of LLM providers for 2026. |

---

## 📝 System Prompts (`prompts/`)

### Core Agent Prompts
| File | Description |
| :--- | :--- |
| `prompts/agent.system.main.md` | **Master System Prompt**: The root prompt that includes all others. |
| `prompts/agent.system.main.role.md` | **Role Definition**: Defines "Fusion Swarms" identity. |
| `prompts/agent.system.main.communication.md` | **JSON Protocol**: STRICT rules for JSON-only communication. |
| `prompts/agent.system.main.environment.md` | **Env Interface**: Describes the Kali Linux / Docker environment. |
| `prompts/agent.system.main.solving.md` | **Solving Logic**: Instructions for step-by-step reasoning. |
| `prompts/agent.system.behaviour.md` | **Behaviour**: Injectable ruleset for dynamic behavior modification. |
| `prompts/agent.system.tools.md` | **Tool Injection**: Placeholder for dynamic tool definitions. |
| `prompts/agent.system.memories.md` | **Memory Injection**: Placeholder for retrieved memories. |

### Tool Prompts
| File | Description |
| :--- | :--- |
| `prompts/agent.system.tool.browser.md` | **Browser Tool**: Instructions for the Playwright agent. |
| `prompts/agent.system.tool.code_exe.md` | **Code Exe**: Instructions for Python/Node/Bash execution. |
| `prompts/agent.system.tool.memory.md` | **Memory Tool**: Instructions for memory_load operations. |
| `prompts/agent.system.tool.a2a_chat.md` | **A2A Tool**: Instructions for Agent-to-Agent chat. |
| `prompts/agent.system.tool.notify_user.md` | **Notify Tool**: Instructions for sending UI notifications. |

### Framework Logic
| File | Description |
| :--- | :--- |
| `prompts/fw.ai_response.md` | **Response Template**: Wrapper for the AI's final JSON output. |
| `prompts/fw.code.running.md` | **Running Status**: "Terminal session X is still running..." message. |
| `prompts/fw.memories_not_found.md` | **No Memory**: JSON response when search yields nothing. |
| `prompts/fw.msg_misformat.md` | **Error Msg**: "You have misformatted your message..." warning. |
| `prompts/fw.tool_result.md` | **Tool Result**: JSON wrapper for returning tool outputs to LLM. |

---

## 🔧 Instruments & Knowledge

| File | Description |
| :--- | :--- |
| `instruments/default/yt_download/yt_download.md` | **YT Download**: Solution guide for downloading YouTube videos. |
| `knowledge/default/main/about/installation.md` | **Install Knowl**: Knowledge base entry for installation steps. |
| `knowledge/default/main/about/github_readme.md` | **Readme Knowl**: Knowledge base entry for the project README. |
=
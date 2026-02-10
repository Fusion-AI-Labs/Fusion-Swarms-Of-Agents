# SITE.md — Sitemap + Page Inventory

> Canonical registry of all pages/routes in Fusion Swarms of Agents.
> **Every new page must be added here BEFORE it is created.**
> Used to prevent duplicate page generation with Google Stitch.

---

## Existing Pages (20 total)

### Core

| Key          | Label     | Description                     | Route / File                            |
|--------------|-----------|---------------------------------|-----------------------------------------|
| `chat`       | Chat      | Main chat interface (not a dashboard page) | —                              |
| `dashboard`  | Dashboard | Command Center overview         | `dashboard/command-center.html`         |
| `messaging`  | Messaging | Multi-channel inbox             | `messaging/messaging-dashboard.html`    |
| `voice`      | Voice     | TTS / STT / Wake               | `voice/voice-dashboard.html`            |

### AI & Models

| Key          | Label        | Description              | Route / File                            |
|--------------|--------------|--------------------------|-----------------------------------------|
| `providers`  | Providers    | LLM provider config      | `providers/providers-dashboard.html`    |
| `tiers`      | Tiers & Budget | Cost management        | `tiers/tiers-dashboard.html`            |
| `prompts`    | Prompts      | Prompt library           | `prompts/prompts-dashboard.html`        |
| `evaluation` | Evaluation   | Model evaluation         | `evaluation/eval-dashboard.html`        |

### Generation

| Key          | Label     | Description              | Route / File                            |
|--------------|-----------|--------------------------|-----------------------------------------|
| `imagegen`   | Image Gen | AI image generation      | `image-gen/image-gen-dashboard.html`    |
| `batch`      | Batch     | Batch processing         | `batch/batch-dashboard.html`            |
| `training`   | Training  | Fine-tuning              | `training/training-dashboard.html`      |
| `uigen`      | UI Gen    | Stitch UI generation     | `ui-gen/ui-gen-dashboard.html`          |

### Automation

| Key          | Label            | Description              | Route / File                            |
|--------------|------------------|--------------------------|-----------------------------------------|
| `workflows`  | Workflows        | n8n integration          | `workflows/workflows-dashboard.html`    |
| `agents`     | Agents           | Agent management         | `agents/agents-dashboard.html`          |
| `tools`      | Tools & Browser  | Playwright, tools        | `tools/tools-dashboard.html`            |

### Infrastructure

| Key          | Label      | Description                  | Route / File                            |
|--------------|------------|------------------------------|-----------------------------------------|
| `deployment` | Deployment | Vercel, Docker               | `deployment/deploy-dashboard.html`      |
| `security`   | Security   | Audit, keys                  | `security/security-dashboard.html`      |
| `mcp`        | MCP        | Model Context Protocol servers | `mcp/mcp-dashboard.html`             |
| `memory`     | Memory     | FAISS, knowledge base        | `memory/memory-dashboard.html`          |
| `settings`   | Settings   | Global config                | `settings/settings-dashboard.html`      |

---

## Navigation Structure

- **Left sidebar:** Accordion nav grouped by Core, AI & Models, Generation, Automation, Infrastructure
- **Dashboard window:** Tab bar across all non-chat pages
- **Right sidebar:** Quick Info, Model Status, Actions

---

## Planned Pages

_None yet._

---

## Rules

1. All pages render inside a KDE-style draggable/resizable window.
2. No new pages may be created unless they are added to this file first.
3. Every new page must be linked from at least one existing page.
4. Keys must be unique across all groups.
5. When adding a planned page, move it from "Planned Pages" to the appropriate group table once implemented.

# Development & DevOps

Tools and workflows for code review, development assistance, and DevOps automation.

---

## PR Review → Telegram Feedback

Review GitHub PRs via Telegram. OpenCode finishes the change → opens a PR → Fusion Swarms reviews the diff and replies in Telegram with "minor suggestions" plus a clear merge verdict (including critical fixes to apply first).

**Integration:** GitHub API + Telegram Bot  
**Platform:** Arch Linux (Rust toolchain)

---

## SNAG Screenshot-to-Markdown

Hotkey a screen region → Gemini vision → instant Markdown in your clipboard.

**Use Case:** Documentation, bug reports, quick notes  
**Requirements:** System screenshot tool + Gemini API  
**Install:** Available on FusionHub

---

## CodexMonitor

System-installed helper (yay/pacman compatible) to list/inspect/watch local OpenAI Codex sessions (CLI + VS Code).

**Features:**
- List active Codex sessions
- Monitor resource usage
- Integration with VS Code workspaces

**Install:**
```bash
yay -S codexmonitor
# or
cargo install codexmonitor
```

---

## Linear CLI

CLI for Linear that integrates with agentic workflows (Claude Code, Fusion Swarms). Manage issues, projects, and workflows from the terminal.

**Commands:**
```bash
fusion linear issues list
fusion linear issue create --title "Bug fix" --priority high
fusion linear project status
```

---

## Beeper CLI

Read, send, and archive messages via Beeper Desktop. Uses Beeper local MCP API so agents can manage all your chats (iMessage, WhatsApp, etc.) in one place.

**Integration:** Beeper Desktop + Fusion Gateway  
**Platforms:** iMessage, WhatsApp, Telegram, Signal, etc.

---

## Jira Skill Builder

Fusion Swarms connected to Jira, then generated a new skill on the fly (before it existed on FusionHub).

**Workflow:**
1. Connect to Jira instance
2. Describe needed automation
3. Fusion generates the skill code
4. Test and deploy

---

## Slack Auto-Support

Watches company Slack channel, responds helpfully, and forwards notifications to Telegram. Autonomously fixed a production bug in a deployed app without being asked.

**Features:**
- Channel monitoring
- Auto-response with context
- Telegram forwarding
- Emergency bug fixes

---

## Related Documentation

- [Automation & Workflows](./automation-workflows.md)
- [Infrastructure & Deployment](./infrastructure-deployment.md)
- [FusionHub](./fusionhub.md)

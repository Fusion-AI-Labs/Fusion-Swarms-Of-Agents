---
page: "command-center"
device: "DESKTOP"
output_html: "queue/command-center.html"
output_png: "queue/command-center.png"
---

# Goal

- Primary user goal: View system-wide status of all agents, models, workflows at a glance
- Secondary goal: Quick-launch common actions (new chat, deploy, run workflow)
- Data shown: Active agents count, model status, recent activity feed, resource usage, alerts
- Primary CTA: "New Chat" button
- Secondary CTA: "Run Workflow", "Deploy", "View Alerts"
- Navigation targets: All 19 dashboard pages via tab bar
- Error/empty states: "No agents running" card, "No recent activity" placeholder

# Page structure requirements

1) Dashboard header with page title + quick action buttons
2) Stats row (4 metric cards: Active Agents, Models Online, Workflows Running, Memory Usage)
3) Activity feed (real-time log of recent agent actions)
4) Agent grid (cards showing running agents with status indicators)
5) Alerts panel (warnings, errors, system notifications)
6) Quick actions grid (launch shortcuts for common tasks)

# Wiring rules (NO placeholders)

- No `href="#"` or dead buttons.
- Every button/link must route to a real page/anchor.
- If something truly can't be wired yet, it MUST be labeled TODO and rendered disabled (non-clickable).

# Design system block (MUST include verbatim)

---BEGIN_DESIGN_SYSTEM---

(NOTE: DESIGN.md not found in repository. Create DESIGN.md with design tokens, color palette, component specs, typography, spacing, shadows, animations, and responsive breakpoints before running Stitch.)

---END_DESIGN_SYSTEM---

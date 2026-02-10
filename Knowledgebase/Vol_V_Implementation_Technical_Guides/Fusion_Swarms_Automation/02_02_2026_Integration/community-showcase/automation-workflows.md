# Automation & Workflows

Real-world automation examples from the Fusion Swarms community.

---

## Wine Cellar Skill in Minutes

Asked Fusion for a local wine cellar skill. It requests a sample CSV export + where to store it, then builds/tests the skill fast (962 bottles in the example).

**Input:** CSV export from wine tracking app  
**Output:** Custom skill with search, inventory, and recommendations  
**Time:** ~5 minutes

---

## Tesco Shop Autopilot

Weekly meal plan → regulars → book delivery slot → confirm order. No APIs, just browser control.

**Workflow:**
1. Generate meal plan
2. Add regular items to cart
3. Find delivery slot
4. Confirm order
5. Send confirmation to user

**Tech:** Browser automation + scheduled execution

---

## Agents UI

Desktop app to manage skills/commands across Agents, Claude, Codex, and Fusion Swarms.

**Features:**
- Unified skill management
- Cross-platform command sync
- Visual workflow builder

**Platform:** Tauri/Rust + React

---

## Winix Air Purifier Control

Claude Code discovered and confirmed the purifier controls, then Fusion takes over to manage room air quality.

**Integration:** WiFi-enabled purifier + air quality sensors  
**Automation:** Auto-adjust based on PM2.5 levels

---

## Pretty Sky Camera Shots

Triggered by a roof camera: ask Fusion to snap a sky photo whenever it looks pretty — it designed a skill and took the shot.

**Trigger:** Camera detects interesting sky conditions  
**Action:** Capture, analyze, share if beautiful

---

## Visual Morning Briefing Scene

A scheduled prompt generates a single "scene" image each morning (weather, tasks, date, favorite post/quote) via a Fusion persona.

**Components:**
- Weather data
- Calendar events
- Task list
- Inspirational quote
- Generated scene image

---

## Padel Court Booking

Playtomic availability checker + booking CLI. Never miss an open court again.

**Features:**
- Monitor court availability
- Auto-book when slots open
- Calendar integration
- Notification on success

---

## Accounting Intake

Community project: Collects PDFs from email, preps documents for tax consultant. Monthly accounting on autopilot.

**Workflow:**
1. Monitor email for PDFs
2. Download and categorize
3. Extract key data
4. Organize by month
5. Package for accountant

---

## Couch Potato Dev Mode

Rebuilt entire personal site via Telegram while watching Netflix — Notion → Astro, 18 posts migrated, DNS to Cloudflare. Never opened a laptop.

**Stack:**
- Source: Notion
- Target: Astro static site
- DNS: Cloudflare
- Interface: Telegram

---

## Job Search Agent

Searches job listings, matches against CV keywords, and returns relevant opportunities with links. Built in 30 minutes using JSearch API.

**Features:**
- Daily job search
- CV keyword matching
- Relevance scoring
- Email digest

---

## Todoist Skill via Telegram

Automated Todoist tasks and had Fusion generate the skill directly in Telegram chat.

**Commands:**
- Add tasks
- Complete tasks
- List today's tasks
- Set priorities

---

## TradingView Analysis

Logs into TradingView via browser automation, screenshots charts, and performs technical analysis on demand. No API needed—just browser control.

**Output:**
- Chart screenshots
- Technical indicators
- Analysis summary
- Entry/exit suggestions

---

## Related Documentation

- [Development & DevOps](./development-devops.md)
- [Knowledge & Memory](./knowledge-memory.md)
- [Voice & Phone](./voice-phone.md)

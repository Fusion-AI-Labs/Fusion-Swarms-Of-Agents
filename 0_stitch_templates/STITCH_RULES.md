# STITCH_RULES.md — Agent Operating Rules (Stitch → Repo)

## Purpose

Use Stitch to generate UI screens + code, then integrate cleanly into the repo with:
- consistent design system
- no placeholders
- verified output
- complete logging (prompts + assets + diffs)

---

## 0) Hard safety boundaries

1) No destructive commands (rm, sudo, disk ops) unless user explicitly approves.
2) Never leak secrets (env vars, tokens, cookies, auth headers, private keys).
3) No "invented" features: if Stitch output doesn't include it, you must implement it or mark it as TODO.
4) No silent rewrites: keep diffs minimal and scoped to the current page/component.

---

## 1) Required project files (source of truth)

- **DESIGN.md** — The design system: typography, spacing, colors, components, layout rules. MUST be copied into each Stitch prompt (as a block) to keep outputs consistent.
- **SITE.md** — Sitemap + what pages already exist + roadmap for next pages. MUST check this before generating anything to avoid duplicating existing pages.
- **stitch.json** — Persist Stitch projectId (do not regenerate projectId every run).
- **next-prompt.md** (optional but recommended) — "Baton" file for next task + YAML frontmatter page name.

(If DESIGN.md doesn't exist, generate it first using your Stitch skills flow / design-md skill pattern.)

---

## 2) Stitch MCP protocol (required tool flow)

### Step A — Discover the Stitch MCP tool prefix
- Call `list_tools` and identify the Stitch MCP namespace prefix (varies by host).

### Step B — Get or create the Stitch project
- If `stitch.json` exists: load `projectId` from it.
- Else:
  - call `[stitch_prefix]:create_project`
  - write returned projectId to `stitch.json` (persist forever)

### Step C — Generate a screen from text
Call:
- `[stitch_prefix]:generate_screen_from_text`
- `projectId`: from stitch.json
- `prompt`: MUST include:
  1. the page goal + page structure
  2. the full DESIGN SYSTEM block copied from DESIGN.md
  3. explicit deviceType (DESKTOP unless told otherwise)
- `deviceType`: DESKTOP (default)

### Step D — Retrieve exports (HTML + screenshot)
Call:
- `[stitch_prefix]:get_screen`
Then download and store:
- `htmlCode.downloadUrl` → save to `queue/{page}.html`
- `screenshot.downloadUrl` → save to `queue/{page}.png`

---

## 3) Integration rules (repo correctness)

1. Promote `queue/{page}.html` into the real site/app location:
   - For this project: convert into Alpine.js x-component at `webui/components/{section}/{page}-dashboard.html`
2. Fix asset paths so they're correct in the deployed environment (relative/public-safe)
3. Wire navigation:
   - Replace `href="#"` placeholders with real routes/pages
   - Add new page to global nav only if it belongs in SITE.md sitemap
4. Enforce consistent shell:
   - headers/footers must match the rest of the project (no one-off chrome)

---

## 4) Verification rules (no "done" without proof)

Minimum:
- Run the project's build/lint/test command(s) for the stack

UI fidelity (recommended):
- Start a local server and open the generated page
- If a Chrome DevTools MCP server is available:
  - navigate to the page
  - take a rendered screenshot
  - compare it against `queue/{page}.png` to catch layout drift

If verification can't be run, you must say exactly why and what command you need from the user.

---

## 5) Required logging (append-only)

Append a log entry for every run to STITCH_LOG.md:

### LOG ENTRY FORMAT
- Timestamp:
- Page:
- Stitch projectId:
- Stitch prompt (full, including design system block):
- Stitch screen id (if provided):
- Saved artifacts:
  - queue/{page}.html
  - queue/{page}.png
- Integration target path(s):
- Diff summary (`git diff --stat`):
- Verification commands + pass/fail:
- Known issues / TODO:

---

## 6) Build rules (project-specific)

- Frontend: NO npm, NO npx. Use Yarn only.
- Backend: Rust with Cargo only.
- Frontend framework: Alpine.js with x-component system (NOT React/Next)
- CSS: Custom properties + manual CSS (no Tailwind in this project)
- Icons: Google Material Symbols Outlined
- State management: Alpine.js stores via `createStore()` proxy pattern

---

## 7) "Build Loop" baton rules (recommended)

If using next-prompt.md:
- The YAML `page:` field determines output filename/page name.
- The baton MUST include the DESIGN SYSTEM block copied from DESIGN.md.
- The baton MUST be updated before finishing so the next iteration has a clear task.

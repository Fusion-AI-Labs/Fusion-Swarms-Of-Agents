# Kali Linux Toolkit Dashboard — Stitch UI Spec

**Brand**: Fusion Swarms Of Agents
**Page**: Kali Linux Toolkit (cybersecurity tool browser)
**Accent Color**: Kali Blue (#367BF5)
**Background**: #0B0F19
**Theme**: Dark cybersecurity terminal aesthetic (Kali Dragon theme)

---

## Page Layout

```
[Header Bar]
[Stats Row: 4 metric cards]
[Tab Bar: Categories | All Tools | Installed | Tool Advisor]
[Tab Content Area]
[Tool Detail Modal (overlay)]
[Error Bar (bottom)]
```

---

## Header Bar

| Element | Type | Details |
|---------|------|---------|
| Icon | material-symbols-outlined `terminal` | Color: #367BF5 (Kali blue) |
| Title | h2 | "Kali Linux Toolkit" |
| Subtitle | span | "600+ Security Tools | 14 Categories | Debian-based" |
| Update Repo button | button | Icon: `sync` (spins while updating), Label: "Update Repo" |
| Refresh button | button | Icon: `refresh` (spins while loading), Label: "Refresh" |

---

## Stats Row (4 Cards)

| Card | Icon | Icon BG | Value | Label |
|------|------|---------|-------|-------|
| Total Tools | `terminal` | blue/12% | "600+" | "Total Tools" |
| Categories | `grid_view` | violet/12% | dynamic (14) | "Categories" |
| Installed | `download_done` | green/12% | dynamic count | "Installed" |
| Repository | `check_circle` or `cancel` | green or red/12% | "Active" or "Not Set" | "Repository" |

---

## Tab Bar

4 tabs, horizontal, scrollable on mobile:

| Tab | Icon | Label |
|-----|------|-------|
| categories | `grid_view` | Categories |
| tools | `handyman` | All Tools |
| installed | `download_done` | Installed |
| suggest | `auto_awesome` | Tool Advisor |

Active tab: Kali blue underline (#367BF5)

---

## Tab: Categories (14 category cards)

Grid layout (auto-fill, min 280px).

Each **category card**:
- Left border: 3px solid category color
- Category icon (material symbol, colored)
- Category name (formatted)
- Description text
- Tool count badge
- Right chevron arrow
- Click: filters All Tools tab by this category

### Category List with Icons and Colors

| Category | Icon | Color | Description | Est. Tools |
|----------|------|-------|-------------|------------|
| information-gathering | `search` | #5D8BF4 | OSINT, reconnaissance, and intelligence gathering | 75 |
| vulnerability-analysis | `bug_report` | #EF4444 | Vulnerability scanning and assessment | 45 |
| web-application-analysis | `language` | #3B82F6 | Web app testing, scanning, and exploitation | 65 |
| database-assessment | `storage` | #8B5CF6 | Database security testing and enumeration | 20 |
| password-attacks | `lock_open` | #F59E0B | Password cracking, brute forcing, and hash attacks | 55 |
| wireless-attacks | `wifi` | #06B6D4 | WiFi, Bluetooth, and RF attacks | 40 |
| reverse-engineering | `settings_backup_restore` | #10B981 | Binary analysis, decompilation, debugging | 30 |
| exploitation-tools | `pest_control` | #EF4444 | Exploitation frameworks and payloads | 45 |
| sniffing-spoofing | `wifi_tethering` | #F97316 | Network sniffing, MITM, and spoofing | 35 |
| post-exploitation | `admin_panel_settings` | #DC2626 | Privilege escalation, lateral movement, persistence | 40 |
| forensics | `fingerprint` | #2563EB | Disk forensics, memory analysis, file recovery | 35 |
| reporting-tools | `summarize` | #6B7280 | Documentation, reporting, and evidence collection | 15 |
| social-engineering-tools | `people` | #EC4899 | Phishing, pretexting, and social attacks | 25 |
| system-services | `dns` | #6366F1 | System utilities, services, and infrastructure | 75 |

---

## Tab: All Tools

### Search Bar
- Search icon left
- Text input: "Search tools by name, description, or keyword..."
- Search button right
- Enter key triggers search

### Category Filter Badge (shown when filtered)
- Category icon + name + close (X) button to clear filter

### Tools Table

| Column | Width | Content |
|--------|-------|---------|
| Tool | 18% | Clickable tool name (opens detail modal) |
| Category | 15% | Color-coded category badge |
| Description | 42% | Tool description text |
| Status | 10% | "Installed" (green) or "Available" (gray) badge |
| Action | 15% | Install button (green) OR Run button (blue) |

### Buttons
- **Install**: green border, download icon, "Install" — uses `apt-get install -y`
- **Run**: blue border, play_arrow icon, "Run"

### Empty State
- `search_off` icon (48px, faded blue)
- "No tools found. Try a different search or select a category."

---

## Tab: Installed

List of installed tool cards:
- Green check_circle icon
- Clickable tool name
- Category badge (color-coded)
- Description text
- Run button (blue, play_arrow icon)

### Empty State
- `inventory_2` icon (48px, faded blue)
- "No tools installed yet. Browse categories or search to find tools."

---

## Tab: Tool Advisor

### Advisor Header
- `auto_awesome` icon (24px, Kali blue)
- Title: "AI Tool Advisor"
- Subtitle: "Describe your security task and get tool recommendations from Kali's arsenal"

### Input
- Textarea (3 rows): "Describe your task..."
- Accent button: `auto_awesome` icon + "Get Suggestions"
- Ctrl+Enter triggers submit

### Example Chips (5)
1. "Scan a web application for vulnerabilities"
2. "Crack WPA2 wireless password"
3. "Perform digital forensics on a disk image"
4. "Exploit a remote service vulnerability"
5. "Enumerate Active Directory users"

Each chip: clickable, fills textarea and auto-submits

### Suggestion Cards
Each card shows:
- Category icon (colored)
- Tool name (bold)
- Category badge
- Description/reason text
- Actions: Install (if not installed) | Run (if installed) | Details button

---

## Tool Detail Modal (Overlay)

### Structure
```
[Overlay background (click to close)]
  [Modal card]
    [Header: icon + name + category badge + status badge + close X]
    [Body]
      [Description section]
      [Package name (apt package)]
      [Version/URL metadata (conditional)]
      [Install button (if not installed, full-width Kali blue accent)]
      [Install progress message]
      [Execute section (if installed)]
        [Terminal input: $ toolname [args...] [Execute button]]
      [Terminal output display]
        [Header: red/yellow/green dots + title]
        [Body: monospace stdout (green) + stderr (red)]
    [/Body]
  [/Modal]
```

### Terminal Style
- Background: #080C14
- Font: JetBrains Mono / Fira Code / monospace
- Header dots: #ef4444, #f59e0b, #22c55e (8px circles)
- Stdout: #22c55e (green text)
- Stderr: #ef4444 (red text)
- Prompt: "$ " prefix (Kali blue)
- Max height: 300px, overflow scroll

---

## Error Bar (bottom)
- Red-tinted background
- Error icon + message text + close X button
- Dismissible

---

## CSS Design Tokens

```css
--kl-accent: #367BF5;
--kl-accent-dim: rgba(54, 123, 245, 0.15);
--kl-bg: #0B0F19;
--kl-card: rgba(255, 255, 255, 0.04);
--kl-card-hover: rgba(255, 255, 255, 0.07);
--kl-border: rgba(255, 255, 255, 0.08);
--kl-text: #e2e8f0;
--kl-text-dim: #94a3b8;
--kl-text-muted: #64748b;
```

## API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/api/kali/status` | System status |
| GET | `/api/kali/categories` | All 14 categories |
| GET | `/api/kali/categories/<cat>` | Tools in category |
| GET | `/api/kali/tools?q=query` | Search tools |
| GET | `/api/kali/tools/<name>` | Tool detail |
| GET | `/api/kali/installed` | Installed tools |
| POST | `/api/kali/install` | Install tool `{"tool":"name"}` via apt-get |
| POST | `/api/kali/run` | Run tool `{"tool":"name","args":[],"timeout":120}` |
| POST | `/api/kali/update` | Update repository (apt-get update) |
| GET | `/api/kali/suggest?task=desc` | Tool recommendations |

## Alpine.js Store: `kaliStore`

Key state: `status`, `categories`, `tools`, `installedTools`, `selectedCategory`, `selectedTool`, `searchQuery`, `suggestions`, `taskDescription`, `activeTab`, `runOutput`, `runError`, `isRunning`, `isInstalling`, `loading`, `error`

## Key Differences from BlackArch Dashboard

| Aspect | BlackArch | Kali |
|--------|-----------|------|
| Accent color | Rose #F43F5E | Blue #367BF5 |
| Background | #0f1117 | #0B0F19 |
| Total tools | 2,850+ | 600+ |
| Categories | 39 | 14 |
| Package manager | pacman | apt-get |
| Install cmd | `pacman -S tool` | `apt-get install -y tool` |
| Update cmd | `pacman -Sy` | `apt-get update` |
| Check installed | `pacman -Q` | `dpkg -l` |
| CSS prefix | `ba-` | `kl-` |
| Store name | `blackarchStore` | `kaliStore` |

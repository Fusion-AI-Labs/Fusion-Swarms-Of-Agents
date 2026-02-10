# BlackArch Arsenal Dashboard — Stitch UI Spec

**Brand**: Fusion Swarms Of Agents
**Page**: BlackArch Arsenal (cybersecurity tool browser)
**Accent Color**: Rose (#F43F5E)
**Background**: #0f1117
**Theme**: Dark cybersecurity terminal aesthetic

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
| Icon | material-symbols-outlined `security` | Color: #F43F5E |
| Title | h2 | "BlackArch Arsenal" |
| Subtitle | span | "2,850+ Security Tools | 39 Categories | Arch Linux Rolling Release" |
| Update Repo button | button | Icon: `sync` (spins while updating), Label: "Update Repo" |
| Refresh button | button | Icon: `refresh` (spins while loading), Label: "Refresh" |

---

## Stats Row (4 Cards)

| Card | Icon | Icon BG | Value | Label |
|------|------|---------|-------|-------|
| Total Tools | `security` | rose/12% | "2,850+" | "Total Tools" |
| Categories | `grid_view` | violet/12% | dynamic (39) | "Categories" |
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

Active tab: rose underline (#F43F5E)

---

## Tab: Categories (39 category cards)

Grid layout (auto-fill, min 280px).

Each **category card**:
- Left border: 3px solid category color
- Category icon (material symbol, colored)
- Category name (formatted, e.g. "Web Application" from "webapp")
- Description text
- Tool count badge
- Right chevron arrow
- Click: filters All Tools tab by this category

### Category List with Icons and Colors

| Category | Icon | Color | Description |
|----------|------|-------|-------------|
| webapp | `language` | #3B82F6 | Web application analysis, exploitation, and testing |
| scanner | `radar` | #F59E0B | Network, port, and vulnerability scanners |
| proxy | `vpn_key` | #8B5CF6 | Proxy and MITM traffic interception |
| windows | `desktop_windows` | #6366F1 | Windows/AD targeting tools |
| dos | `block` | #EF4444 | Denial of service testing |
| cracker | `lock_open` | #F59E0B | Password and hash cracking |
| disassembler | `memory` | #10B981 | Binary disassembly tools |
| sniffer | `wifi_tethering` | #F97316 | Network packet capture and analysis |
| voip | `phone` | #06B6D4 | VoIP security testing |
| exploitation | `bug_report` | #EF4444 | Vulnerability exploitation frameworks |
| recon | `search` | #3B82F6 | Intelligence gathering and OSINT |
| spoof | `masks` | #F97316 | Network spoofing and identity masking |
| forensic | `fingerprint` | #2563EB | Digital forensics and evidence analysis |
| networking | `hub` | #6366F1 | Network utilities and tunneling |
| reversing | `settings_backup_restore` | #10B981 | Reverse engineering and binary analysis |
| mobile | `smartphone` | #EC4899 | Mobile app security testing |
| wireless | `wifi` | #06B6D4 | WiFi and wireless security |
| radio | `radio` | #06B6D4 | SDR and RF analysis |
| fuzzer | `shuffle` | #F59E0B | Application fuzzing |
| binary | `data_object` | #10B981 | Binary exploitation tools |
| backdoor | `door_back` | #DC2626 | Post-exploitation persistence |
| social | `people` | #EC4899 | Social engineering simulation |
| automation | `smart_toy` | #3B82F6 | Automated security workflows |
| crypto | `enhanced_encryption` | #8B5CF6 | Cryptographic analysis |
| honeypot | `hive` | #F59E0B | Honeypot deployment |
| ai | `psychology` | #8B5CF6 | AI-powered security tools |
| decompiler | `code_off` | #10B981 | Code decompilation |
| code-audit | `code` | #3B82F6 | Source code security analysis |
| misc | `category` | #6B7280 | Miscellaneous tools |
| wordlist | `dictionary` | #6B7280 | Wordlist generation |
| bluetooth | `bluetooth` | #3B82F6 | Bluetooth security |
| database | `storage` | #8B5CF6 | Database security testing |
| defensive | `shield` | #22C55E | Defensive monitoring and IDS |
| hardware | `developer_board` | #F59E0B | Hardware hacking |
| tunnel | `route` | #6366F1 | Network tunneling and pivoting |
| malware | `coronavirus` | #DC2626 | Malware detection and analysis |
| fingerprint | `fingerprint` | #3B82F6 | Service/OS fingerprinting |
| automobile | `directions_car` | #F97316 | Vehicle/CAN bus security |
| drone | `flight` | #06B6D4 | Drone security testing |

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
| Category | 12% | Color-coded category badge |
| Description | 45% | Tool description text |
| Status | 10% | "Installed" (green) or "Available" (gray) badge |
| Action | 15% | Install button (green) OR Run button (blue) |

### Buttons
- **Install**: green border, download icon, "Install"
- **Run**: blue border, play_arrow icon, "Run"

### Empty State
- `search_off` icon (48px, faded)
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
- `inventory_2` icon (48px, faded)
- "No tools installed yet. Browse categories or search to find tools."

---

## Tab: Tool Advisor

### Advisor Header
- `auto_awesome` icon (24px, rose)
- Title: "AI Tool Advisor"
- Subtitle: "Describe your security task and get tool recommendations"

### Input
- Textarea (3 rows): "Describe your task..."
- Accent button: `auto_awesome` icon + "Get Suggestions"
- Ctrl+Enter triggers submit

### Example Chips (5)
1. "Scan a network for vulnerabilities"
2. "Crack a password hash"
3. "Analyze a suspicious binary"
4. "Enumerate subdomains of a target"
5. "Capture and analyze network traffic"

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
      [Version/URL metadata (conditional)]
      [Install button (if not installed, full-width accent)]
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
- Background: #0a0e14
- Font: JetBrains Mono / Fira Code / monospace
- Header dots: #ef4444, #f59e0b, #22c55e (8px circles)
- Stdout: #22c55e (green text)
- Stderr: #ef4444 (red text)
- Prompt: "$ " prefix
- Max height: 300px, overflow scroll

---

## Error Bar (bottom)
- Red-tinted background
- Error icon + message text + close X button
- Dismissible

---

## CSS Design Tokens

```css
--ba-accent: #F43F5E;
--ba-accent-dim: rgba(244, 63, 94, 0.15);
--ba-bg: #0f1117;
--ba-card: rgba(255, 255, 255, 0.04);
--ba-card-hover: rgba(255, 255, 255, 0.07);
--ba-border: rgba(255, 255, 255, 0.08);
--ba-text: #e2e8f0;
--ba-text-dim: #94a3b8;
--ba-text-muted: #64748b;
```

## API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/api/blackarch/status` | System status |
| GET | `/api/blackarch/categories` | All 39 categories |
| GET | `/api/blackarch/categories/<cat>` | Tools in category |
| GET | `/api/blackarch/tools?q=query` | Search tools |
| GET | `/api/blackarch/tools/<name>` | Tool detail |
| GET | `/api/blackarch/installed` | Installed tools |
| POST | `/api/blackarch/install` | Install tool `{"tool":"name"}` |
| POST | `/api/blackarch/run` | Run tool `{"tool":"name","args":[],"timeout":120}` |
| POST | `/api/blackarch/update` | Update repository |
| GET | `/api/blackarch/suggest?task=desc` | Tool recommendations |

## Alpine.js Store: `blackarchStore`

Key state: `status`, `categories`, `tools`, `installedTools`, `selectedCategory`, `selectedTool`, `searchQuery`, `suggestions`, `taskDescription`, `activeTab`, `runOutput`, `runError`, `isRunning`, `isInstalling`, `loading`, `error`

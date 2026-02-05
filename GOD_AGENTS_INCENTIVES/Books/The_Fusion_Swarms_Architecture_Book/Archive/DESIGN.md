# Fusion Swarms of Agents -- Design System

> **Source of truth** for every UI screen in this project.
> Feed this file to Google Stitch (or any design tool) to produce
> pixel-consistent mockups and generated screens.

---

## 0. Design Goals

| # | Goal | Rationale |
|---|------|-----------|
| 1 | **KDE-Wayland desktop metaphor** | The dashboard is a windowed environment; every panel is a draggable, resizable window with titlebar chrome, tab bars, and content areas. |
| 2 | **Navy/blue-tinted dark theme by default** | Not pure black -- all surfaces carry a blue undertone (`#0B0F17` base) to convey depth and a professional, futuristic aesthetic. |
| 3 | **Information density without clutter** | Widget cards, data tables, and status indicators are compact but never cramped. Generous but consistent spacing. |
| 4 | **Instant visual feedback** | Every interactive element has a visible hover, focus, and active state. Transitions are fast (150-300ms). |
| 5 | **Progressive enhancement** | Core layout works without JS. Alpine.js `x-component` lazy loading adds interactivity. CSS custom properties allow full re-theming. |
| 6 | **Accessibility first** | Minimum 4.5:1 contrast on body text, visible focus rings, ARIA roles on all custom widgets, reduced-motion support. |

---

## 1. Layout Rules

### 1.1 Top-Level Shell

```
+---------------------+----------------------------+------------------+
| Left Sidebar        | Main Content Area          | Right Sidebar    |
| 250px fixed         | flex: 1 (fills remaining)  | 280px fixed      |
| collapsible (<768px)| min-width: 320px           | collapsible      |
+---------------------+----------------------------+------------------+
```

- **Left sidebar:** `250px` width, column flex, vertically scrollable. Contains navigation, chat list, task list.
- **Right sidebar:** `280px` width, hidden scrollbar (`scrollbar-width: none`). Contains time/date, context, quick info.
- **Main area:** `flex-grow: 1`, contains either the chat view or the KDE-style windowed dashboard.
- **Sidebar transition:** `0.3s ease-in-out` on `margin-left` / visibility.

### 1.2 Window Manager (KDE-style)

Each dashboard panel is a `.dash-window`:

| Property | Value |
|----------|-------|
| `position` | `absolute` within desktop area |
| `min-width` | `420px` |
| `min-height` | `320px` |
| `border-radius` | `16px` (normal) / `12px` (maximized) |
| `z-index` | `2000` base, stacked dynamically |
| `border` | `2px solid rgba(91, 138, 245, 0.25)` |

Windows are **draggable** (titlebar grab handle), **resizable** (8-direction handles: N, S, E, W, NE, NW, SE, SW), and **maximizable**.

### 1.3 Mobile Breakpoints

| Breakpoint | Behavior |
|------------|----------|
| `> 1024px` | Full desktop: both sidebars, windowed dashboard |
| `768px - 1024px` | Tablet: tab labels hidden (icon-only), compressed padding |
| `< 768px` | Mobile: windows become `position: relative; width: 100%; height: 100%`, no border/shadow, sidebars overlay |
| `< 640px` | Compact: smaller tiles (90px), reduced font sizes |

---

## 2. Spacing Scale

All spacing uses CSS custom properties defined in `:root`:

| Token | Value | Use |
|-------|-------|-----|
| `--spacing-xxs` | `0.15rem` (2.4px) | Micro gaps, icon offsets |
| `--spacing-xs` | `0.3125rem` (5px) | Inline padding, small gaps |
| `--spacing-sm` | `0.625rem` (10px) | Card internal padding, list item gaps |
| `--spacing-md` | `1.25rem` (20px) | Section spacing, card padding |
| `--spacing-lg` | `2rem` (32px) | Page-level margins, major separations |

### Additional Spacing Patterns

- **Dashboard page padding:** `1.25rem 1.5rem`
- **Widget grid gap:** `1rem`
- **Tab bar padding:** `6px 8px` container, `8px 16px` per tab
- **Table cell padding:** `0.75rem`
- **Button padding:** `0.5rem 1.5rem` (standard), `0.4rem 0.75rem` (compact/action)

---

## 3. Typography

### 3.1 Font Families

| Token | Value | Use |
|-------|-------|-----|
| `--font-family-main` | `"Rubik", Arial, Helvetica, sans-serif` | All UI text |
| `--font-family-code` | `"Roboto Mono", monospace` | Code blocks, textareas, monospace fields |

Loaded via Google Fonts:
```
@import url("https://fonts.googleapis.com/css2?family=Roboto+Mono:ital,wght@0,100..700;1,100..700&family=Rubik:ital,wght@0,300..900;1,300..900&display=swap");
```

### 3.2 Font Size Scale

| Token | Value | Use |
|-------|-------|-----|
| `--font-size-small` | `0.8rem` | Badges, captions, dropdown items |
| `--font-size-smaller` | `0.9rem` | Secondary text, table cells |
| `--font-size-normal` | `1rem` | Body text, form labels |
| `--font-size-large` | `1.2rem` | Page titles, dashboard headers |

### 3.3 Additional Size References

| Context | Size | Weight |
|---------|------|--------|
| Window title | `0.85rem` | `700` |
| Tab label | `0.7rem` - `0.78rem` | `500` |
| Widget card title | `0.85rem` | `600` |
| Widget card value | `1.8rem` | `700` |
| Status badge | `0.65rem` | `500`, uppercase |
| Table header | `0.9rem` | `600` |
| Page header h2 | `1.2rem` - `1.3rem` | `600` - `700` |

### 3.4 Rendering

```css
-webkit-font-smoothing: antialiased;
-moz-osx-font-smoothing: grayscale;
```

---

## 4. Color Tokens

### 4.1 Dark Theme (Default)

| Role | Token / CSS Variable | Hex | Description |
|------|---------------------|-----|-------------|
| Background | `--color-background` | `#0B0F17` | Page/app background, deep navy |
| Surface | `--color-panel` | `#111827` | Cards, panels, elevated surfaces |
| Surface-2 | `--color-input` | `#0F172A` | Input fields, code editors, secondary surface |
| Border | `--color-border` | `#1F2937` | All borders, dividers, separators |
| Text | `--color-text` | `#E5E7EB` | Primary body text |
| Text muted | `--color-text-muted` | `#9CA3AF` | Secondary/hint text |
| Primary | `--color-highlight` | `#3B82F6` | Links, active states, accent icons |
| Primary hover | -- | `#2563EB` | Hover state for primary actions |
| Success | -- | `#22C55E` | Online status, confirmations, settings accent |
| Warning | -- | `#F59E0B` | Warning badges, budget caution |
| Danger | `--color-accent` | `#EF4444` | Errors, destructive actions, delete buttons |

### 4.2 Semantic Aliases Used in Code

| CSS Variable | Maps to | Notes |
|-------------|---------|-------|
| `--color-background` | `#0B0F17` | Set via `--color-background-dark` |
| `--color-panel` | `#111827` | `--color-panel-dark` |
| `--color-border` | `#1F2937` | `--color-border-dark` (with alpha) |
| `--color-text` | `#E5E7EB` | `--color-text-dark` |
| `--color-highlight` | `#3B82F6` | Used for `.button.confirm`, active links |
| `--color-accent` | `#EF4444` | Close buttons, delete, cancel states |
| `--color-primary` | `#737A81` | Section titles, field labels (neutral primary) |
| `--color-input` | `#0F172A` | Input backgrounds |
| `--color-input-focus` | darker | Input focus background |
| `--color-background-hover` | `color-mix(in srgb, var(--color-border) 50%, transparent)` | Hover overlays |
| `--color-chat-background` | `#0B0F17` | Chat area / dashboard page bg |

### 4.3 Window Chrome Palette

These are used in the window manager and dashboard pages (hardcoded, not CSS vars):

| Element | Color |
|---------|-------|
| Window gradient start | `rgba(18, 20, 32, 0.98)` |
| Window gradient end | `rgba(12, 14, 24, 0.99)` |
| Titlebar gradient start | `rgba(30, 38, 62, 0.98)` |
| Titlebar gradient end | `rgba(22, 26, 44, 0.99)` |
| Accent blue (glow/border) | `rgba(91, 138, 245, *)` i.e. `#5B8AF5` |
| Accent purple (tab indicator) | `rgba(139, 92, 246, *)` i.e. `#8B5CF6` |
| Tab active indicator | `linear-gradient(90deg, #5B8AF5, #8B5CF6, #5B8AF5)` |
| Content area bg | `rgba(14, 16, 26, 0.8)` to `rgba(10, 12, 20, 0.6)` |

### 4.4 Light Theme

Activated by adding `.light-mode` class to body. Overrides all `--color-*-dark` references with `--color-*-light` equivalents:

| Role | Hex |
|------|-----|
| Background | `#FAFAFA` |
| Surface | `#F0F0F0` |
| Text | `#333333` |
| Border | `#BDBDBD` (with alpha) |
| Input | `#E4E4E4` |

---

## 5. Components

### 5.1 Buttons

#### Standard Button (`.button`)

```css
background: var(--color-panel);
border: 1px solid var(--color-border);
border-radius: 6px;
padding: 0.5rem 1.5rem;
font-size: 0.875rem;
font-weight: 500;
min-height: 2em;
transition: all 0.18s cubic-bezier(0.4, 0, 0.2, 1);
```

| Variant | Class | Background | Color |
|---------|-------|------------|-------|
| Default | `.button` | `var(--color-panel)` | `var(--color-text)` |
| Confirm / Primary | `.button.confirm` | `#3B82F6` | `#FFFFFF` |
| Cancel / Danger | `.button.cancel` | `var(--color-panel)` | `#EF4444` |

**Hover:** `transform: scale(1.05); filter: brightness(1.05)`

#### Action Button (`.btn-action`)

Compact, icon-friendly, inline use in tables/cards:

```css
background: none;
border: 1px solid var(--color-border);
padding: 0.25rem;
border-radius: 4px;
opacity: 0.7;
```

**Hover:** `opacity: 1; border-color: #3B82F6; color: #3B82F6; transform: translateY(-1px)`
**Delete hover:** `border-color: #EF4444; color: #EF4444`

#### Quick Action Button (`.quick-action-btn`)

Dashboard-specific, compact:

```css
padding: 0.4rem 0.75rem;
border-radius: 6px;
border: 1px solid var(--color-border);
background: var(--color-panel);
font-size: 0.78rem;
```

**Hover:** `border-color: #3B82F6; color: #FFFFFF`

### 5.2 Inputs

#### Text / Number / Password / Select

```css
width: 100%;
padding: 0.5rem;
border: 1px solid var(--color-border);
border-radius: 0.25rem;
background-color: var(--color-background);    /* #0B0F17 */
color: var(--color-text);                     /* #E5E7EB */
font-family: "Rubik", Arial, Helvetica, sans-serif;
transition: all 0.3s ease;
```

**Focus:** `background: var(--color-background); filter: brightness(1.2)`

#### Textarea

Same as text input plus:
```css
min-height: 100px;
font-family: 'Roboto Mono', monospace;
resize: none;
```

#### Toggle Switch (`.switch`)

```
Width: 2.2rem  |  Height: 1.15rem
Track: #272727 with #535353 border
Knob: #B6B6B6, 0.8rem diameter
Checked track: #3A3A3A
Transition: 0.4s ease-in-out
```

### 5.3 Navigation

#### Left Sidebar

- Width: `250px`, full height
- Contains: logo, new-chat button, chat history list, task list, bottom user area
- Overlay mode on mobile (`z-index: 1002`)

#### Window Titlebar (`.dash-window-titlebar`)

```css
height: 44px;
padding: 0 16px;
background: linear-gradient(180deg, rgba(30,38,62,0.98), rgba(22,26,44,0.99));
border-bottom: 1px solid rgba(91,138,245,0.15);
cursor: grab;
```

Top accent line (2px):
```css
background: linear-gradient(90deg,
  transparent 0%, rgba(91,138,245,0.6) 20%,
  rgba(139,92,246,0.6) 50%, rgba(91,138,245,0.6) 80%,
  transparent 100%);
```

Window control buttons: `32px x 32px`, `border-radius: 8px`, semi-transparent.

#### Window Tab Bar (`.dash-window-tabs`)

```css
background: linear-gradient(180deg, rgba(16,18,30,0.99), rgba(14,16,26,0.99));
border-bottom: 1px solid rgba(91,138,245,0.1);
overflow-x: auto; scrollbar-width: none;
padding: 8px 12px 0;
```

Individual tabs:
- Default: `color: rgba(255,255,255,0.4); font-size: 0.7rem`
- Hover: `color: rgba(255,255,255,0.85); background: rgba(91,138,245,0.08)`
- Active: `color: #FFF; background: linear-gradient(180deg, rgba(91,138,245,0.2), rgba(91,138,245,0.08))`
- Active indicator (bottom 3px bar): `linear-gradient(90deg, #5B8AF5, #8B5CF6, #5B8AF5)` with `box-shadow: 0 0 8px rgba(91,138,245,0.4)`

Right-edge scroll fade: `40px` gradient overlay to hide overflow edge.

#### Per-Page Tab Bar (inside dashboard content)

```css
background: linear-gradient(135deg, rgba(30,38,62,0.6), rgba(22,26,44,0.4));
border: 1px solid rgba(91,138,245,0.12);
border-radius: 12px;
padding: 6px 8px;
```

Tab buttons: `padding: 8px 16px; border-radius: 8px; font-size: 0.78rem`
Active state: `color: #FFF; background: rgba(91,138,245,0.2); border-color: rgba(91,138,245,0.25); box-shadow: 0 0 8px rgba(91,138,245,0.15)`

### 5.4 Cards

#### Widget Card (`.widget-card`)

```css
background-color: var(--color-panel);       /* #111827 */
border: 1px solid var(--color-border);       /* #1F2937 */
border-radius: 10px;
padding: 1rem 1.25rem;
gap: 0.75rem;
transition: border-color 0.2s ease;
```

**Hover:** `border-color: #3B82F6`

#### Dashboard Widget Card (inside `.dash-window-content`)

Gradient backgrounds:
```css
background: linear-gradient(135deg,
  rgba(30, 38, 62, 0.6) 0%,
  rgba(22, 28, 48, 0.4) 100%);
border: 1px solid rgba(91, 138, 245, 0.12);
border-radius: 10px;
box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.04);
```

**Hover:** `border-color: rgba(91, 138, 245, 0.3); box-shadow: 0 2px 12px rgba(91, 138, 245, 0.08)`

#### Widget Grid

```css
display: grid;
grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
gap: 1rem;
```

Wide variant (`.widget-grid-2`): `minmax(460px, 1fr)`

### 5.5 Tables

#### Data Table (`.data-table`)

```css
width: 100%;
border-collapse: collapse;
font-size: 0.9rem;
```

| Part | Style |
|------|-------|
| Header (`th`) | `background: var(--color-panel); font-weight: 600; padding: 0.75rem` |
| Cell (`td`) | `padding: 0.75rem; border-bottom: 1px solid var(--color-border)` |
| Row hover | `background-color: rgba(255,255,255,0.03)` |
| Sortable header | `cursor: pointer` with sort arrow indicator |
| Sticky header | `position: sticky; top: 0; z-index: 10; border-bottom: 2px solid var(--color-border)` |

#### Table Container

```css
border: 1px solid var(--color-border);
border-radius: 0 0 8px 8px;  /* pairs with status bar on top */
overflow: hidden;
```

#### Status Indicators

| Class | Color |
|-------|-------|
| `.status-dot.online` | `#22C55E` |
| `.status-dot.offline` | `#666666` |
| `.status-dot.error` | `#EF4444` |
| `.status-dot.warning` | `#F59E0B` |

Status badges: `font-size: 0.65rem; border-radius: 999px; padding: 0.15rem 0.5rem; text-transform: uppercase`
- Online badge: `background: rgba(34,197,94,0.15); color: #22C55E`
- Error badge: `background: rgba(239,68,68,0.15); color: #EF4444`

### 5.6 Modals

```css
position: fixed; inset: 0;
z-index: 1000 (settings) / 3000 (custom modals);
background-color: rgba(0, 0, 0, 0.75);  /* overlay */
```

Modal content:
```css
background-color: var(--color-panel);
max-width: 800px;
max-height: 90vh;
border-radius: 8px;
box-shadow: 0 4px 16px rgba(0, 0, 0, 0.15);
padding: 24px;
```

### 5.7 Dropdowns

```css
background-color: var(--color-panel);
border: 1px solid var(--color-border);
border-radius: 0.5rem;
box-shadow: 0 4px 16px rgba(0, 0, 0, 0.25);
min-width: 180px;
max-height: 70vh;
z-index: 1010;
```

Items: `padding: var(--spacing-sm) var(--spacing-md); font-size: 0.8rem; opacity: 0.8`
Item hover: `background-color: var(--color-background-hover); opacity: 1`

### 5.8 Tooltips

```css
z-index: 5000;
max-width: 240px;
padding: 0.35rem 0.6rem;
background-color: var(--color-secondary);
border-radius: 0.375rem;
box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
font-size: 0.75rem;
transition: opacity 0.08s ease-in-out;
```

---

## 6. Interaction Rules

### 6.1 Transitions

| Context | Duration | Easing |
|---------|----------|--------|
| Default (`--transition-speed`) | `0.3s` | `ease` |
| Buttons | `0.15s` - `0.18s` | `cubic-bezier(0.4, 0, 0.2, 1)` |
| Hover highlights | `0.15s` | `ease` |
| Sidebar open/close | `0.3s` | `ease-in-out` |
| Window drag/resize | immediate (`will-change: left, top, width, height`) |
| Modal fade | `0.3s` | `cubic-bezier(0.4, 0, 0.2, 1)` |

### 6.2 Hover States

- **Buttons:** `transform: scale(1.05)` or `translateY(-1px)`, plus `filter: brightness(1.05)`
- **Cards:** border color shifts to primary (`#3B82F6` or `rgba(91,138,245,0.3)`)
- **Table rows:** subtle `rgba(255,255,255,0.03)` background
- **Windows:** border and box-shadow intensify (glow effect)
- **Tabs:** text goes to full white, background tints blue

### 6.3 Focus States

- Inputs: `filter: brightness(1.2)` on background
- Custom focus ring where needed: `border-color: var(--color-primary)` or `#3B82F6`

### 6.4 Active/Pressed States

- Buttons: `transform: scale(0.9)` or `opacity: 0.7`
- Attachment remove: `transform: scale(0.9)`
- Window titlebar while dragging: `cursor: grabbing`, intensified gradient

### 6.5 Animations

| Name | Use | Duration |
|------|-----|----------|
| `fadeIn` | Section entrance | `0.3s ease` |
| `heartbeat` | Connection status dot | `1.5s infinite` |
| `spin` | Loading spinners | `1s linear infinite` |
| `slideDown` | Mass action toolbar | `0.3s ease` |
| `logoPulse` | Logo loading state | `2s infinite` |

### 6.6 Alpine.js Patterns

- `[x-cloak]` hides elements until Alpine initializes: `display: none !important`
- `x-component` lazy loads HTML partials into the DOM
- Transitions use Alpine's `x-transition` directives with CSS utility classes: `.transition`, `.duration-300`, `.opacity-0`, `.opacity-100`

---

## 7. Accessibility

### 7.1 Color Contrast

| Pair | Ratio | WCAG Level |
|------|-------|------------|
| `#E5E7EB` on `#0B0F17` | ~14.5:1 | AAA |
| `#9CA3AF` on `#0B0F17` | ~7.2:1 | AAA |
| `#3B82F6` on `#0B0F17` | ~4.8:1 | AA (large text AAA) |
| `#22C55E` on `#0B0F17` | ~7.5:1 | AAA |
| `#EF4444` on `#0B0F17` | ~4.6:1 | AA |
| `#FFF` on `rgba(30,38,62)` titlebar | >10:1 | AAA |

### 7.2 Focus Management

- All interactive elements must be keyboard-reachable
- Custom widgets (dropdowns, modals, windows) use ARIA roles
- Modal open traps focus; Escape key closes
- `tabindex` managed dynamically for window stacking

### 7.3 Motion

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    transition-duration: 0.01ms !important;
  }
}
```

### 7.4 Text Sizing

- `min-width: 320px` on body prevents layout crush
- `-webkit-text-size-adjust: 100%` prevents mobile auto-resize
- Landscape lock: `-webkit-text-size-adjust: none`

### 7.5 Touch

- `.device-touch` class enlarges tap targets (remove buttons scale to `1.25`)
- `.device-pointer` class enables hover-reveal patterns (attachment remove buttons)

---

## 8. Export Rules (Stitch to Repo)

### 8.1 File Organization

| Path | Purpose |
|------|---------|
| `webui/index.css` | Global reset, CSS variables, base styles |
| `webui/css/buttons.css` | All button variants |
| `webui/css/tables.css` | Data tables, filters, pagination, status bars |
| `webui/css/modals.css` | Modal overlays and content |
| `webui/css/settings.css` | Settings form fields, inputs |
| `webui/css/dashboard.css` | Widget cards, grids, activity feeds |
| `webui/css/window-manager.css` | KDE-style window chrome |
| `webui/css/dashboard-pages.css` | Per-page overrides inside windows |
| `webui/css/<feature>.css` | Feature-specific styles (e.g. `agents.css`, `mcp.css`, `security.css`) |
| `webui/components/**/*.html` | Alpine.js HTML partials (lazy-loaded via `x-component`) |
| `webui/vendor/google/google-icons.css` | Material Symbols icon font |

### 8.2 Naming Convention

- **CSS classes:** kebab-case, BEM-inspired but not strict. Prefix by feature: `dash-`, `msg-`, `prov-`, `sec-`, `sdash-`, `wf-`, etc.
- **CSS variables:** `--color-*`, `--spacing-*`, `--font-size-*`, `--font-family-*`, `--border-radius`, `--transition-speed`
- **Component HTML files:** kebab-case, descriptive: `scheduler-task-list.html`, `memory-dashboard.html`

### 8.3 Rules for Generated Screens

1. **Always use CSS custom properties** for colors, spacing, fonts. Never hardcode hex values for token-mapped colors.
2. **Exception:** Window chrome gradients and `rgba()` glow effects may use literal values since they are not tokenized.
3. **Icon syntax:** `<span class="material-symbols-outlined">icon_name</span>` -- always the Outlined variant.
4. **Alpine.js directives:** Use `x-data`, `x-show`, `x-on:click`, `x-bind:class`, `x-text`, `x-html`, `x-component` as appropriate.
5. **No external CSS frameworks.** No Tailwind, no Bootstrap grid. All layout is hand-written CSS Grid / Flexbox.
6. **Global box-sizing:** `border-box` on all elements (set in `index.css`).
7. **Image drag prevention:** All `<img>` tags get `-webkit-user-drag: none; user-select: none`.

### 8.4 Stitch Export Checklist

- [ ] Screen uses only colors from Section 4 tokens
- [ ] Typography matches Section 3 scale
- [ ] Spacing uses `--spacing-*` variables
- [ ] Buttons follow Section 5.1 variants exactly
- [ ] Cards use the correct gradient pattern for dashboard context
- [ ] Tabs follow the unified tab pattern from Section 5.3
- [ ] Tables follow `.data-table` structure from Section 5.5
- [ ] All icons are `material-symbols-outlined`
- [ ] Focus and hover states are defined
- [ ] Mobile breakpoint behavior is specified

---

## 9. Project-Specific Patterns

### 9.1 Window Chrome

| Property | Value |
|----------|-------|
| Border radius | `16px` (normal), `12px` (maximized) |
| Titlebar height | `44px` (`38px` on mobile) |
| Titlebar background | `linear-gradient(180deg, rgba(30,38,62,0.98), rgba(22,26,44,0.99))` |
| Window background | `linear-gradient(165deg, rgba(18,20,32,0.98) 0%, rgba(12,14,24,0.99) 50%, rgba(16,18,28,0.98) 100%)` |
| Backdrop filter | `blur(28px) saturate(1.6)` |
| Active glow | `box-shadow: 0 0 50px rgba(43,90,185,0.25), ...` with `border-color: rgba(91,138,245,0.5)` |
| Top accent line | `2px` gradient: `transparent -> #5B8AF5 -> #8B5CF6 -> #5B8AF5 -> transparent` |
| Control buttons | `32px x 32px`, `border-radius: 8px`, close button hover: red tint |

### 9.2 Sidebar Dimensions

| Sidebar | Width | Behavior |
|---------|-------|----------|
| Left | `250px` | Collapsible, overlay on mobile |
| Right | `280px` | Collapsible, toggle button, hidden scrollbar |

Time/date widget: `position: fixed; right: calc(280px + var(--spacing-lg))` -- adjusts when right sidebar is hidden.

### 9.3 Tab Bars

**Window-level tabs** (`.dash-window-tabs`):
- Horizontal, scrollable, hidden scrollbar
- Right-edge 40px fade overlay
- Active tab: bottom 3px gradient bar `#5B8AF5 -> #8B5CF6 -> #5B8AF5` with glow

**Page-level tabs** (`.msg-tabs`, `.prov-tabs`, etc.):
- Container: `border-radius: 12px`, gradient background `rgba(30,38,62,0.6) -> rgba(22,26,44,0.4)`
- Pill-style tabs: `border-radius: 8px`, active gets `background: rgba(91,138,245,0.2)` and `box-shadow: 0 0 8px rgba(91,138,245,0.15)`

### 9.4 Widget Cards (Dashboard Context)

Inside `.dash-window-content`:

```css
background: linear-gradient(135deg,
  rgba(30, 38, 62, 0.6) 0%,
  rgba(22, 28, 48, 0.4) 100%);
border: 1px solid rgba(91, 138, 245, 0.12);
border-radius: 10px;
box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.04);
```

Hover: blue accent border `rgba(91, 138, 245, 0.3)` with soft glow `0 2px 12px rgba(91, 138, 245, 0.08)`.

Scrollbar accent inside windows: `rgba(91, 138, 245, 0.25)` thumb, `rgba(91, 138, 245, 0.45)` on hover.

### 9.5 Icon Library

**Google Material Symbols Outlined** -- loaded from `webui/vendor/google/google-icons.css`.

Usage:
```html
<span class="material-symbols-outlined">settings</span>
<span class="material-symbols-outlined">dashboard</span>
<span class="material-symbols-outlined">memory</span>
```

Standard icon sizes in context:
| Context | `font-size` |
|---------|-------------|
| Titlebar controls | `16px` |
| Tab icons | `14px` - `15px` |
| Card title icons | `18px` |
| Page header icons | `24px` |
| Button icons | `16px` - `20px` |
| Action button icons | `18px` |

Icon color in headers: `#5B8AF5` with `drop-shadow(0 0 4px rgba(91,138,245,0.3))`.

### 9.6 Budget / Progress Bars

```css
height: 8px;
background-color: var(--color-border);
border-radius: 4px;
overflow: hidden;
```

Fill gradients:
- OK: `linear-gradient(90deg, #22C55E, #4ADE80)`
- Warn: `linear-gradient(90deg, #F59E0B, #FBBF24)`
- Danger: `linear-gradient(90deg, #EF4444, #F87171)`

Transition: `width 0.5s ease`

### 9.7 Loading States

Spinner: `24px` circle, `3px` border, `border-top-color: var(--color-primary)`, `animation: spin 1s linear infinite`.

Empty state: centered text, `padding: 3rem 1rem`, `opacity: 0.8`, container has panel background with border.

Error state: `color: var(--color-accent); border: 1px solid var(--color-accent)`.

---

*Last updated: 2026-01-31*

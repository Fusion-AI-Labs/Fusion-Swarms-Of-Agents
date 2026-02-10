# Professional Desktop Dashboard UI Design Specification

## Executive Summary

This document provides comprehensive design specifications for professional desktop dashboard applications targeting 1920x1080 and larger displays. The specifications are derived from industry-leading design systems (AWS Cloudscape, Atlassian, Material UI, Ant Design, Shopify Polaris) and established UX research (Nielsen Norman Group).

**Target Use Case:** Desktop-first professional applications (not mobile-responsive)
- Minimum viewport: 1920×1080 (Full HD)
- Optimal viewport: 2560×1440 (QHD) and above
- Primary input: Mouse and keyboard
- Use context: 8+ hours/day professional workflows

---

## 1. Layout System

### 1.1 Grid System

**Base Unit:** 8px (industry standard from Material Design, MUI, Ant Design)

```
Spacing Scale (8px base):
┌─────────┬────────┐
│ Token   │ Value  │
├─────────┼────────┤
│ xxs     │ 4px    │
│ xs      │ 8px    │
│ sm      │ 16px   │
│ md      │ 24px   │
│ lg      │ 32px   │
│ xl      │ 48px   │
│ 2xl     │ 64px   │
│ 3xl     │ 96px   │
└─────────┴────────┘
```

**Column Grid:**
- 12-column grid for main content
- Column gutter: 24px (desktop), 32px (large desktop)
- Margins: 32px minimum on each side
- Max content width: None (full-width dashboard design)

### 1.2 Layout Zones

**Three-Zone Layout (Standard Desktop Dashboard):**

```
┌─────────────────────────────────────────────────────────────────────┐
│ HEADER (56-64px height)                                              │
│ ├─ Logo/Brand (left)                                                 │
│ ├─ Global Search (center)                                            │
│ └─ User Actions, Notifications, Profile (right)                      │
├────────┬────────────────────────────────────────────────────────────┤
│        │ BREADCRUMBS / PAGE TITLE                                   │
│        ├────────────────────────────────────────────────────────────┤
│        │                                                            │
│  SIDE  │                      MAIN CONTENT                          │
│  NAV   │                    (Variable width)                        │
│        │                                                            │
│(240-   │  ┌────────────┐  ┌────────────┐  ┌────────────┐            │
│280px)  │  │  WIDGET    │  │  WIDGET    │  │  WIDGET    │            │
│        │  │            │  │            │  │            │            │
│        │  └────────────┘  └────────────┘  └────────────┘            │
│        │                                                            │
│        │  ┌────────────────────────────────────────┐                │
│        │  │          DATA TABLE / CHART            │                │
│        │  └────────────────────────────────────────┘                │
│        │                                                            │
├────────┴────────────────────────────────────────────────────────────┤
│ STATUS BAR / FOOTER (optional, 24-32px)                              │
└─────────────────────────────────────────────────────────────────────┘
```

### 1.3 Responsive Breakpoints (Desktop-First)

```
┌────────────────┬─────────────┬─────────────────────────────────┐
│ Breakpoint     │ Width       │ Usage                           │
├────────────────┼─────────────┼─────────────────────────────────┤
│ sm             │ 1280px      │ Minimum supported width         │
│ md             │ 1440px      │ Standard desktop                │
│ lg             │ 1920px      │ Full HD (primary target)        │
│ xl             │ 2560px      │ QHD / Large monitors            │
│ 2xl            │ 3440px      │ Ultrawide displays              │
│ 3xl            │ 3840px      │ 4K displays                     │
└────────────────┴─────────────┴─────────────────────────────────┘
```

---

## 2. Side Navigation Patterns

### 2.1 Navigation Width

**Expanded State:** 240-280px
- AWS Cloudscape: 280px
- Atlassian: 240px (collapsed: 64px)
- Ant Design: 256px

**Collapsed State:** 64-72px (icon-only mode)

### 2.2 Navigation Structure

**Hierarchical Organization:**
```
┌─────────────────────────────────┐
│ ▼ NAVIGATION                    │  ← Collapsible sections
├─────────────────────────────────┤
│ ● Dashboard                     │  ← Active item
│ ○ Analytics          ▸          │  ← Expandable parent
│ ○ Projects                      │
│ ○ Team                          │
├─────────────────────────────────┤
│ ▼ SETTINGS                      │
├─────────────────────────────────┤
│ ○ General                       │
│ ○ Security                      │
│ ○ Billing                       │
└─────────────────────────────────┘
```

**Navigation Item Specifications:**
- Height: 40px per item
- Icon size: 20px × 20px
- Icon-to-label spacing: 12px
- Indent for nested items: 24px
- Padding: 12px 16px

**Active State Indicators:**
- Left border: 3px solid (primary color)
- Background: rgba(primary, 0.08)
- Text: Primary color

### 2.3 Navigation Behavior

**Hover States:**
- Background: rgba(255,255,255, 0.05) [dark theme]
- Transition: 150ms ease

**Expand/Collapse:**
- Animation: 200ms cubic-bezier(0.4, 0, 0.2, 1)
- Chevron rotation: 180°

**Keyboard Navigation:**
- Tab order: Top to bottom
- Arrow keys: Navigate between items
- Enter/Space: Select item
- Right arrow: Expand collapsed section
- Left arrow: Collapse expanded section

---

## 3. Typography System

### 3.1 Font Stack

**Primary Font (Sans-Serif):**
```css
--font-sans: 
  -apple-system, 
  BlinkMacSystemFont, 
  "Segoe UI", 
  Roboto, 
  "Helvetica Neue", 
  Arial, 
  sans-serif;
```

**Monospace (Code/Numbers):**
```css
--font-mono: 
  "SF Mono", 
  "Monaco", 
  "Inconsolata", 
  "Fira Code", 
  "Consolas", 
  monospace;
```

### 3.2 Type Scale (Desktop Optimized)

Using 14px base with 1.25 scale ratio (major third):

```
┌─────────────────┬──────────┬───────────┬──────────────┬──────────────┐
│ Style           │ Size     │ Weight    │ Line Height  │ Usage        │
├─────────────────┼──────────┼───────────┼──────────────┼──────────────┤
│ Display         │ 48px     │ 600       │ 1.2          │ Page titles  │
│ H1              │ 32px     │ 600       │ 1.25         │ Section      │
│ H2              │ 24px     │ 600       │ 1.3          │ Card titles  │
│ H3              │ 20px     │ 600       │ 1.35         │ Subsections  │
│ H4              │ 16px     │ 600       │ 1.4          │ Widget hdr   │
│ Body Large      │ 16px     │ 400       │ 1.6          │ Emphasized   │
│ Body            │ 14px     │ 400       │ 1.6          │ Default text │
│ Body Small      │ 13px     │ 400       │ 1.5          │ Dense data   │
│ Caption         │ 12px     │ 400       │ 1.5          │ Labels, meta │
│ Overline        │ 11px     │ 600       │ 1.4          │ Categories   │
└─────────────────┴──────────┴───────────┴──────────────┴──────────────┘
```

**Letter Spacing:**
- Body text: -0.01em (slight tightening for screens)
- Headings: -0.02em
- All-caps labels: 0.05em (tracking out)

### 3.3 Data-Specific Typography

**Tabular Numbers:**
- Always use `font-variant-numeric: tabular-nums` for:
  - Currency values
  - Timestamps
  - Statistics
  - Code snippets

**Monospace Applications:**
- Log entries
- API keys/tokens
- Technical identifiers
- Status codes

---

## 4. Color System (Dark Theme Professional)

### 4.1 Core Palette

**Background Colors:**
```css
/* Dark theme - Professional Dashboard */
--bg-primary: #0d1117;        /* Main canvas */
--bg-secondary: #161b22;      /* Cards, panels */
--bg-tertiary: #21262d;       /* Elevated elements */
--bg-hover: rgba(177, 186, 196, 0.12);
--bg-active: rgba(177, 186, 196, 0.20);
```

**Text Colors:**
```css
--text-primary: #e6edf3;      /* Primary text - 90%+ contrast */
--text-secondary: #7d8590;    /* Secondary text - muted */
--text-tertiary: #6e7681;     /* Placeholder, disabled */
--text-disabled: #484f58;     /* Non-interactive */
--text-inverse: #0d1117;      /* On accent backgrounds */
```

**Border/Divider Colors:**
```css
--border-default: #30363d;
--border-muted: #21262d;
--border-accent: #58a6ff;
```

### 4.2 Accent Colors

**Primary Action (Blue):**
```css
--primary-100: #cae8ff;
--primary-200: #a5d6ff;
--primary-300: #79c0ff;
--primary-400: #58a6ff;    /* Main accent */
--primary-500: #388bfd;
--primary-600: #1f6feb;
```

**Status Colors:**
```css
/* Success - Green */
--success-fg: #3fb950;
--success-bg: rgba(46, 160, 67, 0.15);
--success-border: rgba(46, 160, 67, 0.4);

/* Warning - Amber/Orange */
--warning-fg: #d29922;
--warning-bg: rgba(187, 128, 9, 0.15);
--warning-border: rgba(187, 128, 9, 0.4);

/* Danger - Red */
--danger-fg: #f85149;
--danger-bg: rgba(248, 81, 73, 0.15);
--danger-border: rgba(248, 81, 73, 0.4);

/* Info - Blue */
--info-fg: #58a6ff;
--info-bg: rgba(56, 139, 253, 0.15);
--info-border: rgba(56, 139, 253, 0.4);
```

### 4.3 Data Visualization Colors

**Categorical Palette (8 colors):**
```css
--data-blue:    #58a6ff;
--data-green:   #3fb950;
--data-purple:  #bc8cff;
--data-orange:  #ff9f40;
--data-cyan:    #39c5cf;
--data-red:     #f85149;
--data-yellow:  #ffd166;
--data-pink:    #ff7b72;
```

**Sequential (Heatmap):**
```css
--seq-1: #0d1117;
--seq-2: #161b22;
--seq-3: #30363d;
--seq-4: #484f58;
--seq-5: #6e7681;
--seq-6: #7d8590;
--seq-7: #b1b8c0;
--seq-8: #e6edf3;
```

---

## 5. Component Specifications

### 5.1 Buttons

**Sizing:**
```
┌───────────┬──────────┬──────────┬──────────────────┐
│ Size      │ Height   │ Padding  │ Font             │
├───────────┼──────────┼──────────┼──────────────────┤
│ Small     │ 28px     │ 0 12px   │ 12px, weight 500 │
│ Medium    │ 36px     │ 0 16px   │ 14px, weight 500 │  ← Default
│ Large     │ 44px     │ 0 24px   │ 16px, weight 500 │
│ X-Large   │ 56px     │ 0 32px   │ 16px, weight 600 │
└───────────┴──────────┴──────────┴──────────────────┘
```

**Target Size Requirements (Fitts's Law):**
- Minimum: 44×44px (WCAG 2.1 AA)
- Recommended: 48×48px for primary actions
- Icon-only buttons: 36×36px minimum

**Button Styles:**
```css
/* Primary */
.btn-primary {
  background: var(--primary-500);
  color: white;
  border: none;
}
.btn-primary:hover {
  background: var(--primary-600);
}

/* Secondary */
.btn-secondary {
  background: var(--bg-tertiary);
  color: var(--text-primary);
  border: 1px solid var(--border-default);
}

/* Ghost */
.btn-ghost {
  background: transparent;
  color: var(--text-primary);
  border: none;
}
.btn-ghost:hover {
  background: var(--bg-hover);
}
```

### 5.2 Data Tables

**Cell Spacing:**
- Horizontal padding: 16px
- Vertical padding: 12px (compact), 16px (default), 20px (relaxed)
- Row height: 48px (default), 40px (compact)

**Header Styling:**
- Background: var(--bg-tertiary)
- Font: 12px, weight 600, uppercase, letter-spacing 0.05em
- Text color: var(--text-secondary)

**Row Styling:**
- Border-bottom: 1px solid var(--border-muted)
- Hover background: var(--bg-hover)
- Selected background: rgba(56, 139, 253, 0.1)

**Data Density Guidelines:**
- Comfortable: 56px row height, 16px padding
- Compact: 40px row height, 12px padding (for data-heavy views)
- Always provide density toggle in table toolbar

### 5.3 Cards / Widgets

**Structure:**
```
┌─────────────────────────────────────┐
│ Card Header (48-56px)               │
│ ├─ Title (H4)                       │
│ └─ Actions (right)                  │
├─────────────────────────────────────┤
│                                     │
│ Card Body                           │
│ Padding: 16px or 24px               │
│                                     │
├─────────────────────────────────────┤
│ Card Footer (optional, 40px)        │
└─────────────────────────────────────┘
```

**Visual Styling:**
```css
.card {
  background: var(--bg-secondary);
  border: 1px solid var(--border-default);
  border-radius: 8px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.3);
}
```

**Widget Grid Sizing:**
- Small widgets: 1×1 grid cell (min 300px)
- Medium widgets: 2×1 grid cells
- Large widgets: 2×2 grid cells
- Full-width: Full grid width

### 5.4 Forms / Inputs

**Input Sizing:**
```
┌───────────────┬──────────┬─────────────┬──────────┐
│ Size          │ Height   │ Padding     │ Font     │
├───────────────┼──────────┼─────────────┼──────────┤
│ Small         │ 32px     │ 0 12px      │ 13px     │
│ Medium        │ 40px     │ 0 16px      │ 14px     │  ← Default
│ Large         │ 48px     │ 0 16px      │ 16px     │
└───────────────┴──────────┴─────────────┴──────────┘
```

**Input Styling:**
```css
.input {
  background: var(--bg-primary);
  border: 1px solid var(--border-default);
  border-radius: 6px;
  color: var(--text-primary);
  transition: border-color 150ms, box-shadow 150ms;
}

.input:focus {
  border-color: var(--primary-400);
  box-shadow: 0 0 0 3px rgba(56, 139, 253, 0.3);
  outline: none;
}

.input::placeholder {
  color: var(--text-tertiary);
}
```

**Label Styling:**
- Font: 14px, weight 500
- Margin-bottom: 8px
- Color: var(--text-secondary)

### 5.5 Tooltips

**Specifications:**
- Max-width: 240px
- Padding: 8px 12px
- Background: var(--bg-tertiary)
- Border: 1px solid var(--border-default)
- Border-radius: 6px
- Font: 13px, line-height 1.5
- Shadow: 0 4px 12px rgba(0, 0, 0, 0.5)
- Arrow: 8px

**Delay Timing:**
- Show: 400ms (prevents accidental triggers)
- Hide: 0ms (immediate on mouse leave)

### 5.6 Dropdowns / Menus

**Sizing:**
- Min-width: 180px
- Max-width: 320px
- Item height: 40px
- Item padding: 0 12px

**Styling:**
```css
.menu {
  background: var(--bg-secondary);
  border: 1px solid var(--border-default);
  border-radius: 8px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5);
  padding: 4px;
}

.menu-item {
  border-radius: 6px;
  padding: 0 12px;
  height: 40px;
}

.menu-item:hover {
  background: var(--bg-hover);
}
```

---

## 6. Data Density Best Practices

### 6.1 Information Density Guidelines

**Screen Real Estate Targets:**
- **Low Density:** 60-70% whitespace (onboarding, marketing)
- **Medium Density:** 40-50% whitespace (standard dashboards)
- **High Density:** 20-30% whitespace (data-heavy, power user tools)

**Professional Dashboard Recommendation:** Medium-High density (30-40% whitespace)

### 6.2 Data Table Density

```
┌──────────────┬────────────┬───────────────┬─────────────────────┐
│ Density      │ Row Height │ Cell Padding  │ Use Case            │
├──────────────┼────────────┼───────────────┼─────────────────────┤
│ Relaxed      │ 64px       │ 20px          │ Marketing, overview │
│ Default      │ 48px       │ 16px          │ Standard dashboards │
│ Compact      │ 40px       │ 12px          │ Data analysis       │
│ Ultra        │ 32px       │ 8px           │ Monitoring, logs    │
└──────────────┴────────────┴───────────────┴─────────────────────┘
```

### 6.3 Visual Hierarchy for Dense Data

1. **Z-Pattern Reading:** Place critical actions in top-left
2. **F-Pattern:** Align data for left-edge scanning
3. **Whitespace Grouping:** Use 24px between logical sections
4. **Consistent Alignment:**
   - Text: Left-aligned
   - Numbers: Right-aligned
   - Status: Center-aligned with icon + text
   - Actions: Right-aligned

### 6.4 Progressive Disclosure

**Strategies for High-Density Screens:**
- Expandable rows for detail views
- Hover-reveal secondary actions
- "Show more" for truncated content
- Drill-down navigation
- Keyboard shortcuts for power users

---

## 7. Mouse-Optimized Interactions

### 7.1 Hover States

**Standard Hover:**
- Background color shift
- Transition: 150ms ease
- Cursor: pointer

**Data Row Hover:**
- Background: var(--bg-hover)
- Show row actions (edit, delete)
- Highlight row with left border accent

**Card Hover:**
- Subtle elevation increase
- Border color: var(--border-default) → var(--primary-400)
- Shadow enhancement

### 7.2 Right-Click Context Menus

**Implementation:**
- Trigger: Right-click (contextmenu event)
- Position: Offset 2px from cursor
- Close: Click outside, Escape key, or selection
- Items: 5-10 maximum (group with separators)

**Menu Items:**
- Primary action at top
- Destructive actions at bottom (with separator)
- Keyboard shortcuts displayed on right

### 7.3 Selection Patterns

**Single Select:**
- Click to select
- Visual: Background highlight + left border

**Multi Select:**
- Checkbox column in tables
- Shift+click for range selection
- Ctrl/Cmd+click for individual toggle
- Select all checkbox in header

**Bulk Actions:**
- Appear in toolbar when items selected
- Counter badge showing selection count

---

## 8. Keyboard Navigation & Shortcuts

### 8.1 Focus Indicators

**Requirements (WCAG 2.1):**
- Minimum 3:1 contrast ratio
- Visible on all backgrounds
- Consistent across components

**Styling:**
```css
:focus-visible {
  outline: 2px solid var(--primary-400);
  outline-offset: 2px;
}
```

### 8.2 Navigation Patterns

**Tab Order:**
1. Skip link (hidden until focused)
2. Header navigation
3. Side navigation
4. Main content (landmark)
5. Footer

**Within Components:**
- Arrow keys for navigating lists, dropdowns
- Escape to close modals, dropdowns
- Enter/Space to activate

### 8.3 Recommended Keyboard Shortcuts

```
┌─────────────────────┬────────────────────────────────┐
│ Shortcut            │ Action                         │
├─────────────────────┼────────────────────────────────┤
│ ?                   │ Show keyboard shortcut help    │
│ / or Cmd+K          │ Focus global search            │
│ Esc                 │ Close modal/dropdown, deselect │
│ g + d               │ Go to Dashboard                │
│ g + a               │ Go to Analytics                │
│ g + p               │ Go to Projects                 │
│ n                   │ Create new (contextual)        │
│ e                   │ Edit selected item             │
│ Delete or Cmd+Del   │ Delete selected item           │
│ r                   │ Refresh data                   │
│ f                   │ Focus filter/search            │
│ ]                   │ Next page                      │
│ [                   │ Previous page                  │
│ Cmd+/               │ Toggle sidebar                 │
└─────────────────────┴────────────────────────────────┘
```

---

## 9. Layout Examples by Platform

### 9.1 Grafana-Inspired Layout

```
┌────────────────────────────────────────────────────────────────────┐
│ [Logo] Grafana                    [Star] [Share] [TV] [User ▼]    │
├────────┬───────────────────────────────────────────────────────────┤
│ ▼ DASH │                                                           │
│ ● Home │  ┌─────────────────────────────────────────────────────┐  │
│ ○ BROWSE│  │ REFRESH: [Last 5 min ▼] [Refresh] [Zoom] [Settings] │  │
│ ○ EXPLORE│ └─────────────────────────────────────────────────────┘  │
│ ○ ALERTING│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐     │
│          │  │   GRAPH      │ │   STAT       │ │   GAUGE      │     │
│ ▼ CONFIG │  │              │ │  [big num]   │ │   [dial]     │     │
│ ○ DATASRC│  │  [line chart]│ │              │ │              │     │
│ ○ USERS  │  └──────────────┘ └──────────────┘ └──────────────┘     │
│          │  ┌─────────────────────────────────────────────────┐   │
│          │  │              LOGS / TABLE                       │   │
│          │  │  [timestamp] [level] [message]                  │   │
│          │  │  [timestamp] [level] [message]                  │   │
│          │  └─────────────────────────────────────────────────┘   │
└──────────┴─────────────────────────────────────────────────────────┘
```

**Key Characteristics:**
- Collapsible tree navigation
- Time range selector prominent
- Widget-based grid layout
- Dense data presentation

### 9.2 AWS Console-Inspired Layout

```
┌────────────────────────────────────────────────────────────────────┐
│ Services  [Search services...]  [Bell] [?] [User @ Account ▼]     │
├────────┬───────────────────────────────────────────────────────────┤
│        │ EC2 > Instances > i-0abcd1234                             │
│        ├───────────────────────────────────────────────────────────┤
│ FAVORITES│  Instance Summary                                         │
│ ● EC2  │  ┌──────────────────────────────────────────────────────┐ │
│ ● S3   │  │ Instance ID: i-0abcd1234          [Connect] [Actions]│ │
│ ● RDS  │  │ State: ● Running                                      │ │
│ ● VPC  │  │ Instance type: t3.medium                              │ │
│        │  └──────────────────────────────────────────────────────┘ │
│        │                                                           │
│        │  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐          │
│        │  │ Details     │ │ Security    │ │ Networking  │          │
│        │  │ Monitoring  │ │ Storage     │ │ Tags        │          │
│        │  └─────────────┘ └─────────────┘ └─────────────┘          │
│        │                                                           │
│        │  [Tab content area with data tables/forms]                │
│        │                                                           │
└────────┴───────────────────────────────────────────────────────────┘
```

**Key Characteristics:**
- Services dropdown (mega menu)
- Clear breadcrumb navigation
- Tab-based content organization
- Property panel pattern

### 9.3 Vercel-Inspired Layout

```
┌────────────────────────────────────────────────────────────────────┐
│ [Logo]  Dashboard  Activity  Usage  Settings       [New Project +] │
├────────┬───────────────────────────────────────────────────────────┤
│        │ Projects (12)                              [Filter] [View]│
│        ├───────────────────────────────────────────────────────────┤
│        │  ┌─────────────────────────────────────────────────────┐  │
│        │  │ my-project                  [Status: Ready ●]       │  │
│        │  │ ─────────────────────────────────────────────────   │  │
│        │  │ main  3m ago  [Preview] [Visit] [•••]              │  │
│        │  └─────────────────────────────────────────────────────┘  │
│        │  ┌─────────────────────────────────────────────────────┐  │
│        │  │ another-app                 [Status: Error ●]       │  │
│        │  │ ─────────────────────────────────────────────────   │  │
│        │  │ develop  2h ago  [Preview] [Visit] [•••]           │  │
│        │  └─────────────────────────────────────────────────────┘  │
│        │                                                           │
└────────┴───────────────────────────────────────────────────────────┘
```

**Key Characteristics:**
- Minimal header
- Card-based list layout
- Status indicators prominent
- Clean, spacious design

---

## 10. Implementation Checklist

### Layout & Structure
- [ ] 8px base grid system implemented
- [ ] Side navigation: 240-280px expanded, 64-72px collapsed
- [ ] 12-column grid for main content
- [ ] Minimum 32px margins
- [ ] Responsive breakpoints defined for desktop sizes

### Typography
- [ ] 14px base font size
- [ ] Type scale using 1.25 ratio
- [ ] Tabular nums for numerical data
- [ ] Proper font stack with fallbacks
- [ ] Letter spacing tuned for screen reading

### Color System
- [ ] Complete dark theme palette
- [ ] Primary accent color (5-6 shades)
- [ ] Status colors (success, warning, danger, info)
- [ ] Data visualization palette
- [ ] WCAG 2.1 AA contrast compliance (4.5:1 text, 3:1 UI)

### Components
- [ ] Buttons: 4 sizes (28px, 36px, 44px, 56px)
- [ ] Tables: 4 density modes
- [ ] Cards with consistent padding (16-24px)
- [ ] Inputs with focus states
- [ ] Tooltips with proper delays
- [ ] Dropdowns with keyboard navigation

### Interactions
- [ ] Hover states on all interactive elements
- [ ] Right-click context menus
- [ ] Multi-select with checkboxes
- [ ] Loading states and skeletons
- [ ] Confirmation dialogs for destructive actions

### Keyboard Support
- [ ] Visible focus indicators
- [ ] Logical tab order
- [ ] Arrow key navigation for lists
- [ ] Keyboard shortcuts documented
- [ ] Skip navigation link

---

## 11. References & Resources

### Design Systems Referenced
1. **AWS Cloudscape** - https://cloudscape.design
2. **Atlassian Design System** - https://atlassian.design
3. **Material UI** - https://mui.com
4. **Ant Design** - https://ant.design
5. **Shopify Polaris** - https://polaris.shopify.com
6. **Radix UI Colors** - https://radix-ui.com/colors
7. **Tailwind CSS** - https://tailwindcss.com

### Research Sources
1. **Nielsen Norman Group** - https://nngroup.com
   - Fitts's Law applications
   - Keyboard accessibility
   - Confirmation dialog guidelines
   - Application design mistakes

2. **Refactoring UI** - https://refactoringui.com
   - Color palette building
   - Visual hierarchy

### Platform Examples Analyzed
- Grafana Dashboards
- AWS Console / Cloudscape
- Azure Portal
- Datadog
- Vercel Dashboard
- GitHub Interface

---

## 12. CSS Variables Reference

```css
:root {
  /* Base */
  --space-unit: 8px;
  
  /* Spacing */
  --space-xxs: 4px;
  --space-xs: 8px;
  --space-sm: 16px;
  --space-md: 24px;
  --space-lg: 32px;
  --space-xl: 48px;
  --space-2xl: 64px;
  
  /* Layout */
  --sidebar-width: 256px;
  --sidebar-collapsed: 64px;
  --header-height: 56px;
  --footer-height: 32px;
  
  /* Border Radius */
  --radius-sm: 4px;
  --radius-md: 6px;
  --radius-lg: 8px;
  --radius-xl: 12px;
  
  /* Shadows */
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.3);
  --shadow-md: 0 4px 12px rgba(0, 0, 0, 0.5);
  --shadow-lg: 0 8px 24px rgba(0, 0, 0, 0.5);
  
  /* Transitions */
  --transition-fast: 150ms ease;
  --transition-normal: 200ms cubic-bezier(0.4, 0, 0.2, 1);
  --transition-slow: 300ms cubic-bezier(0.4, 0, 0.2, 1);
}
```

---

*Document Version: 1.0*
*Last Updated: February 2026*
*Target Platform: Desktop Web Applications (1920×1080+)*

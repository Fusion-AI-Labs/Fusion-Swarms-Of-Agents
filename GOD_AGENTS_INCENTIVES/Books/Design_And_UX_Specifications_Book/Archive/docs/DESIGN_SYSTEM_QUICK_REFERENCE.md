# Desktop Dashboard Design System - Quick Reference

## Quick Stats
- **Target Resolution:** 1920×1080 (Full HD) minimum
- **Base Grid:** 8px
- **Base Font Size:** 14px
- **Side Nav Width:** 256px (expanded), 64px (collapsed)
- **Header Height:** 56px

---

## Spacing Scale

| Token | Value | Common Usage |
|-------|-------|--------------|
| `xs` | 4px | Tight padding, icon gaps |
| `sm` | 8px | Component padding |
| `md` | 16px | Card padding, form gaps |
| `lg` | 24px | Section spacing |
| `xl` | 32px | Page margins |
| `2xl` | 48px | Large sections |
| `3xl` | 64px | Major divisions |

---

## Typography Scale

| Element | Size | Weight | Line Height |
|---------|------|--------|-------------|
| Display | 48px | 600 | 1.2 |
| H1 | 32px | 600 | 1.25 |
| H2 | 24px | 600 | 1.3 |
| H3 | 20px | 600 | 1.35 |
| H4 | 16px | 600 | 1.4 |
| Body | 14px | 400 | 1.6 |
| Small | 13px | 400 | 1.5 |
| Caption | 12px | 400 | 1.5 |
| Overline | 11px | 600 | 1.4 (uppercase, 0.05em tracking) |

---

## Dark Theme Colors

### Backgrounds
```
Canvas:      #0d1117  (main background)
Secondary:   #161b22  (cards, panels)
Tertiary:    #21262d  (elevated elements)
Hover:       rgba(177, 186, 196, 0.12)
Active:      rgba(177, 186, 196, 0.20)
```

### Text
```
Primary:     #e6edf3  (90%+ contrast)
Secondary:   #7d8590  (subheadings)
Tertiary:    #6e7681  (placeholders)
Disabled:    #484f58  (non-interactive)
```

### Primary Accent (Blue)
```
400: #58a6ff  (main)
500: #388bfd  (hover)
600: #1f6feb  (active)
```

### Status Colors
```
Success: #3fb950 (green)
Warning: #d29922 (amber)
Danger:  #f85149 (red)
Info:    #58a6ff (blue)
```

---

## Button Sizes

| Size | Height | Padding | Font |
|------|--------|---------|------|
| Small | 28px | 0 12px | 12px |
| Medium | 36px | 0 16px | 14px |
| Large | 44px | 0 24px | 16px |
| X-Large | 56px | 0 32px | 16px |

**Minimum touch target:** 44×44px

---

## Input Sizes

| Size | Height | Padding | Font |
|------|--------|---------|------|
| Small | 32px | 0 12px | 13px |
| Medium | 40px | 0 16px | 14px |
| Large | 48px | 0 16px | 16px |

---

## Data Table Density

| Density | Row Height | Cell Padding | Use Case |
|---------|------------|--------------|----------|
| Relaxed | 64px | 20px | Marketing |
| Default | 48px | 16px | Standard |
| Compact | 40px | 12px | Data analysis |
| Ultra | 32px | 8px | Monitoring |

---

## Border Radius

| Token | Value | Usage |
|-------|-------|-------|
| sm | 4px | Small buttons, tags |
| md | 6px | Inputs, buttons |
| lg | 8px | Cards, panels |
| xl | 12px | Modals, popovers |

---

## Shadows (Dark Theme)

```css
--shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.3);
--shadow-md: 0 4px 12px rgba(0, 0, 0, 0.5);
--shadow-lg: 0 8px 24px rgba(0, 0, 0, 0.5);
--shadow-xl: 0 16px 48px rgba(0, 0, 0, 0.6);
```

---

## Transitions

```css
--transition-fast: 150ms ease;
--transition-normal: 200ms cubic-bezier(0.4, 0, 0.2, 1);
--transition-slow: 300ms cubic-bezier(0.4, 0, 0.2, 1);
```

---

## Z-Index Scale

| Layer | Z-Index |
|-------|---------|
| Dropdown | 100 |
| Sticky | 200 |
| Fixed | 300 |
| Modal Backdrop | 400 |
| Modal | 500 |
| Popover | 600 |
| Tooltip | 700 |
| Toast | 800 |

---

## Keyboard Shortcuts (Recommended)

| Shortcut | Action |
|----------|--------|
| `?` | Show help |
| `/` or `Cmd+K` | Global search |
| `Esc` | Close modal, deselect |
| `g + d` | Go to Dashboard |
| `n` | Create new |
| `e` | Edit selected |
| `Delete` | Delete selected |
| `r` | Refresh data |
| `f` | Focus filter |

---

## Data Density Guidelines

- **Low Density:** 60-70% whitespace (onboarding)
- **Medium Density:** 40-50% whitespace (standard)
- **High Density:** 20-30% whitespace (power tools)

**Professional Dashboard Target:** Medium-High (30-40% whitespace)

---

## Layout Breakpoints (Desktop-First)

| Name | Width | Usage |
|------|-------|-------|
| sm | 1280px | Minimum supported |
| md | 1440px | Standard desktop |
| lg | 1920px | Full HD (primary) |
| xl | 2560px | QHD |
| 2xl | 3440px | Ultrawide |
| 3xl | 3840px | 4K |

---

## CSS Custom Properties Usage

```css
/* Example component using design tokens */
.my-component {
  padding: var(--space-4);
  background: var(--bg-secondary);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-lg);
  font-size: var(--text-base);
  color: var(--text-primary);
  box-shadow: var(--shadow-sm);
  transition: background var(--transition-fast);
}

.my-component:hover {
  background: var(--bg-hover);
}
```

---

## File Structure

```
docs/
├── DESKTOP_DASHBOARD_DESIGN_SPECIFICATION.md  (Full specification)
├── DESIGN_SYSTEM_QUICK_REFERENCE.md            (This file)
├── dashboard-theme.css                         (CSS implementation)
└── component-examples.html                     (Live examples)
```

---

## Implementation Priority

### Phase 1: Foundation
1. CSS custom properties (colors, spacing, typography)
2. Base HTML elements (reset + base styles)
3. Typography system

### Phase 2: Layout
1. App shell (header, sidebar, main)
2. Grid system
3. Responsive breakpoints

### Phase 3: Components
1. Buttons
2. Forms/Inputs
3. Cards

### Phase 4: Data Display
1. Tables (all densities)
2. Badges
3. Charts/widgets

### Phase 5: Interactions
1. Modals
2. Dropdowns
3. Tooltips
4. Keyboard navigation

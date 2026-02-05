# BOOK 9: Design and UX Specifications
## Design system references and desktop/UI specifications

**Compiled:** 2026-02-04
**Sources:** 3 documents (archived verbatim)
**Purpose:** A compiled reference of UI/UX specifications and design system documents (verbatim source text).

---

### Table of Contents

- [Chapter 1: Design System and UI Specs](#chapter-1-design-system-and-ui-specs)
  - [1.1 KDE Plasma Wayland UI Design Specification](#11-kde-plasma-wayland-ui-design-specification)
  - [1.2 DESIGN SYSTEM QUICK REFERENCE](#12-design-system-quick-reference)
  - [1.3 DESKTOP DASHBOARD DESIGN SPECIFICATION](#13-desktop-dashboard-design-specification)

---

## Chapter 1: Design System and UI Specs

### 1.1 KDE Plasma Wayland UI Design Specification

**Source:** `KDE_Plasma_Wayland_UI_Design_Specification.md`
**Archived As:** `Archive/KDE_Plasma_Wayland_UI_Design_Specification.md`
**Chronology Hint:** 2026-02-02 (from file modified time)

---

### KDE Plasma Wayland UI Design Specification

#### Comprehensive Design System for Breeze Theme

**Version:** 1.0  
**Based on:** KDE Plasma 6, Breeze Theme  
**Last Updated:** 2026-02-02

---

#### 1. Overview

KDE Plasma 6 represents the latest generation of the KDE Plasma desktop environment, featuring Wayland as the default graphical session with X11 support secondary. The Breeze theme is the default visual style, characterized by:

- Clean, modern aesthetics with subtle gradients
- High contrast for accessibility
- Flexible theming system with light and dark variants
- Consistent visual language across applications
- Smooth animations and transitions
- Support for accent colors

---

#### 2. Color Palette

##### 2.1 Breeze Dark Theme Colors

###### Primary Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-primary` | 61, 174, 233 | `#3DAEE9` | Primary accent, selection, focus states |
| `--color-primary-hover` | 61, 174, 233 | `#3DAEE9` | Hover states (same as primary) |
| `--color-primary-active` | 29, 153, 243 | `#1D99F3` | Active/pressed states |

###### Background Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-window-bg` | 32, 35, 38 | `#202326` | Window background |
| `--color-view-bg` | 20, 22, 24 | `#141618` | View/Content area background |
| `--color-view-bg-alt` | 29, 31, 34 | `#1D1F22` | Alternate row background |
| `--color-button-bg` | 41, 44, 48 | `#292C30` | Button background |
| `--color-tooltip-bg` | 41, 44, 48 | `#292C30` | Tooltip background |
| `--color-header-bg` | 41, 44, 48 | `#292C30` | Header background |
| `--color-complementary-bg` | 32, 35, 38 | `#202326` | Complementary areas |

###### Surface Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-surface` | 41, 44, 48 | `#292C30` | Cards, panels, elevated surfaces |
| `--color-surface-alt` | 32, 35, 38 | `#202326` | Alternate surface |

###### Foreground/Text Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-text` | 252, 252, 252 | `#FCFCFC` | Primary text |
| `--color-text-inactive` | 161, 169, 177 | `#A1A9B1` | Inactive/disabled text |
| `--color-text-link` | 29, 153, 243 | `#1D99F3` | Links |
| `--color-text-visited` | 155, 89, 182 | `#9B59B6` | Visited links |

###### Semantic Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-success` | 39, 174, 96 | `#27AE60` | Success states |
| `--color-warning` | 246, 116, 0 | `#F67400` | Warning states |
| `--color-error` | 218, 68, 83 | `#DA4453` | Error states |
| `--color-info` | 61, 174, 233 | `#3DAEE9` | Info states |

###### Window Decoration Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-titlebar-active` | 39, 44, 49 | `#272C31` | Active window titlebar |
| `--color-titlebar-inactive` | 32, 36, 40 | `#202428` | Inactive window titlebar |
| `--color-frame` | 49, 54, 59 | `#31363B` | Window frame |

##### 2.2 Breeze Light Theme Colors (Inferred from Dark)

###### Primary Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-primary` | 61, 174, 233 | `#3DAEE9` | Primary accent |
| `--color-primary-hover` | 61, 174, 233 | `#3DAEE9` | Hover states |
| `--color-primary-active` | 29, 153, 243 | `#1D99F3` | Active states |

###### Background Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-window-bg` | 239, 240, 241 | `#EFF0F1` | Window background |
| `--color-view-bg` | 252, 252, 252 | `#FCFCFC` | View/Content area (almost white) |
| `--color-view-bg-alt` | 246, 246, 246 | `#F6F6F6` | Alternate row background |
| `--color-button-bg` | 239, 240, 241 | `#EFF0F1` | Button background |
| `--color-tooltip-bg` | 49, 54, 59 | `#31363B` | Tooltip background (dark) |

###### Foreground/Text Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-text` | 35, 38, 41 | `#232629` | Primary text |
| `--color-text-inactive` | 112, 111, 110 | `#706F6E` | Inactive/disabled text |
| `--color-text-link` | 29, 153, 243 | `#1D99F3` | Links |

##### 2.3 Accent Color Support

KDE Plasma supports user-selected accent colors. When enabled, the accent color replaces the default Breeze blue (`#3DAEE9`) throughout the interface.

---

#### 3. Typography

##### 3.1 Font Family

| Context | Font Family | Fallback |
|---------|-------------|----------|
| Primary UI | Noto Sans | "Open Sans", "Segoe UI", sans-serif |
| Monospace | Noto Mono | "Hack", "Consolas", monospace |

##### 3.2 Font Sizes

Based on `Kirigami.Theme.defaultFont.pointSize` as the base unit:

| Element | Size (pt) | Size (px at 96 DPI) | Usage |
|---------|-----------|---------------------|-------|
| Heading Level 1 | 20pt | 27px | Page titles |
| Heading Level 2 | 16pt | 21px | Section headers |
| Heading Level 3 | 14pt | 19px | Sub-sections |
| Heading Level 4 | 12pt | 16px | Card titles |
| Body Text | 10pt | 13px | Default content |
| Small Text | 8pt | 11px | Captions, hints |

##### 3.3 Font Weights

| Weight | Value | Usage |
|--------|-------|-------|
| Normal | 400 | Body text, labels |
| Semi-Bold | 600 | Emphasis, selected items |
| Bold | 700 | Headings, important text |

##### 3.4 Line Heights

| Context | Line Height | Notes |
|---------|-------------|-------|
| Body text | 1.5 | Comfortable reading |
| Headings | 1.2 | Tighter for titles |
| Lists | 1.6 | Extra space for scanability |

---

#### 4. Layout Principles

##### 4.1 Grid System

Based on `Kirigami.Units.gridUnit` (typically 16px at standard DPI):

| Unit | Value | Usage |
|------|-------|-------|
| `gridUnit` | 16px | Base unit for all spacing |
| `smallSpacing` | 4px | Minimum spacing, borders |
| `largeSpacing` | 24px | Section spacing |

##### 4.2 Spacing Scale

| Token | Value | Usage |
|-------|-------|-------|
| `--spacing-xs` | 4px | Tight spacing, icon gaps |
| `--spacing-sm` | 8px | Compact spacing |
| `--spacing-md` | 16px | Standard spacing (1 gridUnit) |
| `--spacing-lg` | 24px | Large spacing |
| `--spacing-xl` | 32px | Section margins |
| `--spacing-xxl` | 48px | Major section breaks |

##### 4.3 Layout Margins

| Context | Margin | Notes |
|---------|--------|-------|
| Top-level windows | 10px | `Layout_TopLevelMarginWidth` |
| Child containers | 6px | `Layout_ChildMarginWidth` |
| Default spacing | 6px | Between elements |

##### 4.4 Icon Sizes

| Size Token | Pixels | Usage |
|------------|--------|-------|
| `small` | 16px | List icons, inline actions |
| `smallMedium` | 22px | Toolbar buttons |
| `medium` | 32px | Dialog icons |
| `large` | 48px | Application icons |
| `huge` | 64px | Welcome pages |
| `enormous` | 128px | Hero images |

---

#### 5. Component Styles

##### 5.1 Buttons

###### Primary Button
```css
.button-primary {
  background-color: #3DAEE9;
  color: #FCFCFC;
  border-radius: 4px;
  padding: 6px 16px;
  min-width: 80px;
  border: none;
  font-weight: 600;
}
```

###### Secondary Button
```css
.button-secondary {
  background-color: #292C30; /* Dark theme */
  color: #FCFCFC;
  border-radius: 4px;
  padding: 6px 16px;
  border: 1px solid transparent;
}
```

###### Button States
| State | Background | Border | Notes |
|-------|------------|--------|-------|
| Default | `--color-button-bg` | transparent | |
| Hover | `--color-button-bg` (lighter) | `--color-primary` | 20% lighter |
| Pressed | `--color-primary` | `--color-primary` | |
| Disabled | `--color-button-bg` | transparent | 50% opacity |
| Focus | `--color-button-bg` | `--color-primary` | 2px outline |

##### 5.2 Cards

```css
.card {
  background-color: #292C30;
  border-radius: 5px;
  padding: 16px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
}
```

##### 5.3 Input Fields

```css
.input {
  background-color: #141618;
  color: #FCFCFC;
  border: 1px solid transparent;
  border-radius: 4px;
  padding: 6px 12px;
  min-height: 32px;
}

.input:focus {
  border-color: #3DAEE9;
  outline: none;
}
```

###### Frame Width: 6px (`LineEdit_FrameWidth`)

##### 5.4 Checkboxes and Radio Buttons

| Property | Value |
|----------|-------|
| Size | 20px × 20px |
| Border Radius (Checkbox) | 4px (`Frame_FrameRadius - 1`) |
| Focus Margin | 2px |
| Item Spacing | 4px |

##### 5.5 Tabs

| Property | Value |
|----------|-------|
| Tab Margin Height | 4px |
| Tab Margin Width | 8px |
| Tab Min Width | 80px |
| Tab Min Height | 30px |
| Tab Static Min Height | 34px |
| Tab Item Spacing | 8px |
| Tab Overlap | 1px |
| Active Effect Size | 3px |

##### 5.6 Sliders

| Property | Value |
|----------|-------|
| Control Thickness | 20px |
| Groove Thickness | 6px |
| Tick Length | 8px |
| Tick Margin Width | 2px |

##### 5.7 Progress Bars

| Property | Value |
|----------|-------|
| Thickness | 6px |
| Item Spacing | 4px |
| Busy Indicator Size | 14px |

##### 5.8 Scrollbars

| Property | Value |
|----------|-------|
| Slider Width | 8px |
| Min Slider Height | 20px |
| Extend | 21px |
| No Button Height | 3px |

##### 5.9 Tooltips

| Property | Value |
|----------|-------|
| Frame Width | 3px |
| Background (Dark) | `#292C30` |
| Background (Light) | `#31363B` |
| Text Color | `#FCFCFC` |

---

#### 6. Acrylic/Glass Morphism Effects

##### 6.1 Blur and Transparency

KDE Plasma uses the following blur and transparency values:

| Element | Blur Radius | Opacity | Notes |
|---------|-------------|---------|-------|
| Panel Background | 48px | 90% | `blurDeviation` = 12 |
| Dialog Background | 32px | 85% | |
| Tooltip | 16px | 95% | |
| Window Background | 0px | 100% | Solid unless configured |

##### 6.2 Shadow System

Window shadows are defined in `breezedecoration.cpp`:

| Shadow Size | Offset | Radius | Opacity |
|-------------|--------|--------|---------|
| Small | 0, 4px | 16px | 100% |
| Medium | 0, 8px | 32px | 90% |
| Large | 0, 12px | 48px | 80% |
| Very Large | 0, 16px | 64px | 70% |

Secondary shadow layer:
| Shadow Size | Offset | Radius | Opacity |
|-------------|--------|--------|---------|
| Small | 0, -2px | 8px | 40% |
| Medium | 0, -4px | 16px | 30% |
| Large | 0, -6px | 24px | 20% |
| Very Large | 0, -8px | 32px | 10% |

##### 6.3 Frame Radius

| Property | Value |
|----------|-------|
| Standard Frame Radius | 5px (`Frame_FrameRadius`) |
| CheckBox Radius | 4px (`Frame_FrameRadius - 1`) |
| Window Corner Radius | Scaled based on DPI |

---

#### 7. Iconography

##### 7.1 Icon Style

Breeze Icons follow these principles:

- **Style**: Flat, monochrome for symbolic icons; colorful for application icons
- **Base Grid**: 16×16px (small) to 128×128px (scalable)
- **Stroke Width**: 1.5px - 2px
- **Corner Radius**: 1-2px for square elements
- **Line Caps**: Rounded
- **Line Joins**: Rounded

##### 7.2 Icon Naming

Icons follow the FreeDesktop Icon Naming Specification:
- `edit-copy` - Copy action
- `edit-cut` - Cut action
- `edit-paste` - Paste action
- `document-new` - New document
- `document-save` - Save
- `go-next` - Navigate forward
- `go-previous` - Navigate back
- `list-add` - Add item
- `list-remove` - Remove item

##### 7.3 Icon Usage

- Small icons (16px): Lists, menus
- Medium icons (22px): Toolbars
- Large icons (32px): Dialogs
- Scalable: Application launchers

---

#### 8. Window Decorations

##### 8.1 Title Bar

| Property | Active Window | Inactive Window |
|----------|--------------|-----------------|
| Background | `#272C31` | `#202428` |
| Text Color | `#FCFCFC` | `#A1A9B1` |
| Button Size | 24px - 28px | 24px - 28px |
| Top Margin | Variable based on settings | |
| Bottom Margin | Variable based on settings | |
| Side Margin | Variable based on settings | |

##### 8.2 Border Sizes

| Size | Width |
|------|-------|
| None | 0px |
| Tiny | 1-4px |
| Normal | 2× smallSpacing |
| Large | 3× smallSpacing |
| Very Large | 4× smallSpacing |
| Huge | 5× smallSpacing |
| Very Huge | 6× smallSpacing |
| Oversized | 10× smallSpacing |

##### 8.3 Button Specifications

| Button Type | Symbol | Behavior |
|-------------|--------|----------|
| Close | X | Close window |
| Maximize | □ | Maximize/Restore |
| Minimize | _ | Minimize window |
| Restore | □ (overlapping) | Restore from maximized |

##### 8.4 Button Sizes

| Size | Calculation |
|------|-------------|
| Tiny | 1× gridUnit |
| Small | 1.5× gridUnit |
| Default | 2× gridUnit (32px) |
| Large | 2.5× gridUnit |
| Very Large | 3.5× gridUnit |

---

#### 9. Animation and Transitions

##### 9.1 Animation Duration

| Context | Duration | Notes |
|---------|----------|-------|
| Short | 100ms | Hover states, quick feedback |
| Medium | 150ms | Focus transitions |
| Long | 200ms | Window state changes |
| Custom | Factor × 100ms | Based on `AnimationDurationFactor` |

##### 9.2 Easing Curves

| Context | Easing Function |
|---------|-----------------|
| Hover | `QEasingCurve::Linear` |
| Shadow Animation Active | `QEasingCurve::OutCubic` |
| Shadow Animation Inactive | `QEasingCurve::InCubic` |

##### 9.3 Animation Types

```cpp
// From breeze.h
enum AnimationMode {
    AnimationNone = 0,
    AnimationHover = 0x1,
    AnimationFocus = 0x2,
    AnimationEnable = 0x4,
    AnimationPressed = 0x8,
};
```

##### 9.4 Opacity Transitions

| State | Opacity Value |
|-------|--------------|
| Active window | 1.0 (100%) |
| Inactive window | 0.5 (50%) |
| Disabled element | 0.5 (50%) |

---

#### 10. Plasma 6 Specific Features

##### 10.1 Wayland Default Session

- Plasma 6 uses Wayland as the default session
- X11 support is secondary and will be removed in Plasma 6.8
- Enhanced support for HDR and color management
- Improved fractional scaling

##### 10.2 Floating Panels

- Panels float by default in Plasma 6
- Can be configured with auto-hide mode
- Resizable, including conversion to dock mode

##### 10.3 Accent Color System

Users can select custom accent colors that propagate throughout the interface:
- Selection highlights
- Focus indicators
- Progress bars
- Checkboxes and radio buttons
- Slider handles

##### 10.4 Sound Theme

- Default sound theme: "Ocean"
- Replaces previous "Oxygen" sound theme

---

#### 11. CSS/Tailwind Configuration

##### 11.1 Tailwind Config (JavaScript)

```javascript
// tailwind.config.js
module.exports = {
  theme: {
    extend: {
      colors: {
        // Primary
        primary: {
          DEFAULT: '#3DAEE9',
          hover: '#3DAEE9',
          active: '#1D99F3',
        },
        // Dark Theme
        dark: {
          window: '#202326',
          view: '#141618',
          'view-alt': '#1D1F22',
          surface: '#292C30',
          'surface-alt': '#202326',
          button: '#292C30',
          tooltip: '#292C30',
          header: '#292C30',
          titlebar: {
            active: '#272C31',
            inactive: '#202428',
          },
          frame: '#31363B',
        },
        // Light Theme
        light: {
          window: '#EFF0F1',
          view: '#FCFCFC',
          'view-alt': '#F6F6F6',
          surface: '#EFF0F1',
          button: '#EFF0F1',
          tooltip: '#31363B',
          header: '#EFF0F1',
        },
        // Text
        text: {
          primary: '#FCFCFC',
          secondary: '#A1A9B1',
          link: '#1D99F3',
          visited: '#9B59B6',
        },
        // Semantic
        success: '#27AE60',
        warning: '#F67400',
        error: '#DA4453',
        info: '#3DAEE9',
      },
      spacing: {
        'grid': '16px',
        'small': '4px',
        'large': '24px',
        'xs': '4px',
        'sm': '8px',
        'md': '16px',
        'lg': '24px',
        'xl': '32px',
        'xxl': '48px',
      },
      borderRadius: {
        'frame': '5px',
        'control': '4px',
        'checkbox': '4px',
      },
      fontSize: {
        'h1': ['20pt', { lineHeight: '1.2' }],
        'h2': ['16pt', { lineHeight: '1.2' }],
        'h3': ['14pt', { lineHeight: '1.2' }],
        'h4': ['12pt', { lineHeight: '1.2' }],
        'body': ['10pt', { lineHeight: '1.5' }],
        'small': ['8pt', { lineHeight: '1.5' }],
      },
      boxShadow: {
        'small': '0 4px 16px rgba(0, 0, 0, 0.4)',
        'medium': '0 8px 32px rgba(0, 0, 0, 0.36)',
        'large': '0 12px 48px rgba(0, 0, 0, 0.32)',
        'card': '0 2px 8px rgba(0, 0, 0, 0.3)',
      },
      backdropBlur: {
        'panel': '48px',
        'dialog': '32px',
        'tooltip': '16px',
      },
      transitionTimingFunction: {
        'breeze-linear': 'linear',
        'breeze-out': 'cubic-bezier(0.33, 1, 0.68, 1)',
        'breeze-in': 'cubic-bezier(0.32, 0, 0.67, 0)',
      },
      transitionDuration: {
        '100': '100ms',
        '150': '150ms',
        '200': '200ms',
      },
    },
  },
}
```

##### 11.2 CSS Variables

```css
:root {
  /* Grid Units */
  --grid-unit: 16px;
  --small-spacing: 4px;
  --large-spacing: 24px;
  
  /* Frame */
  --frame-radius: 5px;
  --frame-width: 2px;
  
  /* Animation */
  --duration-short: 100ms;
  --duration-medium: 150ms;
  --duration-long: 200ms;
  --easing-linear: linear;
  --easing-out-cubic: cubic-bezier(0.33, 1, 0.68, 1);
  --easing-in-cubic: cubic-bezier(0.32, 0, 0.67, 0);
}

/* Dark Theme */
[data-theme="dark"] {
  --color-window-bg: #202326;
  --color-view-bg: #141618;
  --color-view-bg-alt: #1D1F22;
  --color-surface: #292C30;
  --color-button-bg: #292C30;
  --color-text: #FCFCFC;
  --color-text-inactive: #A1A9B1;
  --color-primary: #3DAEE9;
  --color-frame: #31363B;
  --color-titlebar-active: #272C31;
  --color-titlebar-inactive: #202428;
  --color-success: #27AE60;
  --color-warning: #F67400;
  --color-error: #DA4453;
}

/* Light Theme */
[data-theme="light"] {
  --color-window-bg: #EFF0F1;
  --color-view-bg: #FCFCFC;
  --color-view-bg-alt: #F6F6F6;
  --color-surface: #EFF0F1;
  --color-button-bg: #EFF0F1;
  --color-text: #232629;
  --color-text-inactive: #706F6E;
  --color-primary: #3DAEE9;
  --color-frame: #BDC3C7;
  --color-titlebar-active: #D9DDE0;
  --color-titlebar-inactive: #EFF0F1;
  --color-success: #27AE60;
  --color-warning: #F67400;
  --color-error: #DA4453;
}
```

---

#### 12. Implementation Guidelines

##### 12.1 Color Sets

Kirigami uses different color sets for different contexts:

| Color Set | Usage | Dark Theme BG | Light Theme BG |
|-----------|-------|---------------|----------------|
| View | Item views, lists | `#141618` | `#FCFCFC` |
| Window | Windows, chrome areas | `#202326` | `#EFF0F1` |
| Button | Buttons | `#292C30` | `#EFF0F1` |
| Selection | Selected areas | `#3DAEE9` | `#3DAEE9` |
| Tooltip | Tooltips | `#292C30` | `#31363B` |
| Complementary | Complementary areas | `#202326` | `#31363B` |

##### 12.2 Contrast Requirements

- Minimum contrast ratio: 4.5:1 for normal text
- Large text: 3:1 minimum
- UI components: 3:1 minimum

##### 12.3 Responsive Considerations

- Use `gridUnit` as base for scalable spacing
- Support fractional scaling (125%, 150%, 175%, 200%)
- Test at multiple DPI settings

---

#### 13. Resources

##### 13.1 Official Documentation

- [KDE Human Interface Guidelines](https://develop.kde.org/hig/)
- [Kirigami Documentation](https://develop.kde.org/docs/getting-started/kirigami/)
- [Plasma Theme Tutorial](https://develop.kde.org/docs/plasma/theme/)
- [Breeze Icons](https://github.com/KDE/breeze-icons)

##### 13.2 Source Repositories

- [breeze (Artwork & Styles)](https://github.com/KDE/breeze)
- [kirigami (UI Framework)](https://github.com/KDE/kirigami)
- [plasma-workspace](https://github.com/KDE/plasma-workspace)
- [breeze-icons](https://github.com/KDE/breeze-icons)

##### 13.3 Tools

- **Kirigami Gallery**: Showcase of Kirigami components
- **Icon Explorer**: Browse Breeze icons (part of plasma-sdk)
- **Kontrast**: WCAG color contrast checker
- **Inkscape**: SVG editing with Plasma extensions

---

#### 14. Changelog

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-02-02 | Initial specification based on KDE Plasma 6 and Breeze theme |

---

#### License

This specification is based on the KDE Breeze theme which is licensed under:
- LGPL-2.0-or-later (for artwork and styles)
- GPL-2.0-or-later (for application styles)

---

*Note: This document was compiled from official KDE documentation, source code analysis, and the Breeze theme color files. For the most up-to-date information, always refer to the official KDE documentation at develop.kde.org.*

---

### 1.2 DESIGN SYSTEM QUICK REFERENCE

**Source:** `docs/DESIGN_SYSTEM_QUICK_REFERENCE.md`
**Archived As:** `Archive/docs/DESIGN_SYSTEM_QUICK_REFERENCE.md`
**Chronology Hint:** 2026-02-02 (from file modified time)

---

### Desktop Dashboard Design System - Quick Reference

#### Quick Stats
- **Target Resolution:** 1920×1080 (Full HD) minimum
- **Base Grid:** 8px
- **Base Font Size:** 14px
- **Side Nav Width:** 256px (expanded), 64px (collapsed)
- **Header Height:** 56px

---

#### Spacing Scale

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

#### Typography Scale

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

#### Dark Theme Colors

##### Backgrounds
```
Canvas:      #0d1117  (main background)
Secondary:   #161b22  (cards, panels)
Tertiary:    #21262d  (elevated elements)
Hover:       rgba(177, 186, 196, 0.12)
Active:      rgba(177, 186, 196, 0.20)
```

##### Text
```
Primary:     #e6edf3  (90%+ contrast)
Secondary:   #7d8590  (subheadings)
Tertiary:    #6e7681  (placeholders)
Disabled:    #484f58  (non-interactive)
```

##### Primary Accent (Blue)
```
400: #58a6ff  (main)
500: #388bfd  (hover)
600: #1f6feb  (active)
```

##### Status Colors
```
Success: #3fb950 (green)
Warning: #d29922 (amber)
Danger:  #f85149 (red)
Info:    #58a6ff (blue)
```

---

#### Button Sizes

| Size | Height | Padding | Font |
|------|--------|---------|------|
| Small | 28px | 0 12px | 12px |
| Medium | 36px | 0 16px | 14px |
| Large | 44px | 0 24px | 16px |
| X-Large | 56px | 0 32px | 16px |

**Minimum touch target:** 44×44px

---

#### Input Sizes

| Size | Height | Padding | Font |
|------|--------|---------|------|
| Small | 32px | 0 12px | 13px |
| Medium | 40px | 0 16px | 14px |
| Large | 48px | 0 16px | 16px |

---

#### Data Table Density

| Density | Row Height | Cell Padding | Use Case |
|---------|------------|--------------|----------|
| Relaxed | 64px | 20px | Marketing |
| Default | 48px | 16px | Standard |
| Compact | 40px | 12px | Data analysis |
| Ultra | 32px | 8px | Monitoring |

---

#### Border Radius

| Token | Value | Usage |
|-------|-------|-------|
| sm | 4px | Small buttons, tags |
| md | 6px | Inputs, buttons |
| lg | 8px | Cards, panels |
| xl | 12px | Modals, popovers |

---

#### Shadows (Dark Theme)

```css
--shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.3);
--shadow-md: 0 4px 12px rgba(0, 0, 0, 0.5);
--shadow-lg: 0 8px 24px rgba(0, 0, 0, 0.5);
--shadow-xl: 0 16px 48px rgba(0, 0, 0, 0.6);
```

---

#### Transitions

```css
--transition-fast: 150ms ease;
--transition-normal: 200ms cubic-bezier(0.4, 0, 0.2, 1);
--transition-slow: 300ms cubic-bezier(0.4, 0, 0.2, 1);
```

---

#### Z-Index Scale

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

#### Keyboard Shortcuts (Recommended)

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

#### Data Density Guidelines

- **Low Density:** 60-70% whitespace (onboarding)
- **Medium Density:** 40-50% whitespace (standard)
- **High Density:** 20-30% whitespace (power tools)

**Professional Dashboard Target:** Medium-High (30-40% whitespace)

---

#### Layout Breakpoints (Desktop-First)

| Name | Width | Usage |
|------|-------|-------|
| sm | 1280px | Minimum supported |
| md | 1440px | Standard desktop |
| lg | 1920px | Full HD (primary) |
| xl | 2560px | QHD |
| 2xl | 3440px | Ultrawide |
| 3xl | 3840px | 4K |

---

#### CSS Custom Properties Usage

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

#### File Structure

```
docs/
├── DESKTOP_DASHBOARD_DESIGN_SPECIFICATION.md  (Full specification)
├── DESIGN_SYSTEM_QUICK_REFERENCE.md            (This file)
├── dashboard-theme.css                         (CSS implementation)
└── component-examples.html                     (Live examples)
```

---

#### Implementation Priority

##### Phase 1: Foundation
1. CSS custom properties (colors, spacing, typography)
2. Base HTML elements (reset + base styles)
3. Typography system

##### Phase 2: Layout
1. App shell (header, sidebar, main)
2. Grid system
3. Responsive breakpoints

##### Phase 3: Components
1. Buttons
2. Forms/Inputs
3. Cards

##### Phase 4: Data Display
1. Tables (all densities)
2. Badges
3. Charts/widgets

##### Phase 5: Interactions
1. Modals
2. Dropdowns
3. Tooltips
4. Keyboard navigation

---

### 1.3 DESKTOP DASHBOARD DESIGN SPECIFICATION

**Source:** `docs/DESKTOP_DASHBOARD_DESIGN_SPECIFICATION.md`
**Archived As:** `Archive/docs/DESKTOP_DASHBOARD_DESIGN_SPECIFICATION.md`
**Chronology Hint:** 2026-02-02 (from file modified time)

---

### Professional Desktop Dashboard UI Design Specification

#### Executive Summary

This document provides comprehensive design specifications for professional desktop dashboard applications targeting 1920x1080 and larger displays. The specifications are derived from industry-leading design systems (AWS Cloudscape, Atlassian, Material UI, Ant Design, Shopify Polaris) and established UX research (Nielsen Norman Group).

**Target Use Case:** Desktop-first professional applications (not mobile-responsive)
- Minimum viewport: 1920×1080 (Full HD)
- Optimal viewport: 2560×1440 (QHD) and above
- Primary input: Mouse and keyboard
- Use context: 8+ hours/day professional workflows

---

#### 1. Layout System

##### 1.1 Grid System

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

##### 1.2 Layout Zones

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

##### 1.3 Responsive Breakpoints (Desktop-First)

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

#### 2. Side Navigation Patterns

##### 2.1 Navigation Width

**Expanded State:** 240-280px
- AWS Cloudscape: 280px
- Atlassian: 240px (collapsed: 64px)
- Ant Design: 256px

**Collapsed State:** 64-72px (icon-only mode)

##### 2.2 Navigation Structure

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

##### 2.3 Navigation Behavior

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

#### 3. Typography System

##### 3.1 Font Stack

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

##### 3.2 Type Scale (Desktop Optimized)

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

##### 3.3 Data-Specific Typography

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

#### 4. Color System (Dark Theme Professional)

##### 4.1 Core Palette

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

##### 4.2 Accent Colors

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

##### 4.3 Data Visualization Colors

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

#### 5. Component Specifications

##### 5.1 Buttons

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

##### 5.2 Data Tables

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

##### 5.3 Cards / Widgets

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

##### 5.4 Forms / Inputs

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

##### 5.5 Tooltips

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

##### 5.6 Dropdowns / Menus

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

#### 6. Data Density Best Practices

##### 6.1 Information Density Guidelines

**Screen Real Estate Targets:**
- **Low Density:** 60-70% whitespace (onboarding, marketing)
- **Medium Density:** 40-50% whitespace (standard dashboards)
- **High Density:** 20-30% whitespace (data-heavy, power user tools)

**Professional Dashboard Recommendation:** Medium-High density (30-40% whitespace)

##### 6.2 Data Table Density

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

##### 6.3 Visual Hierarchy for Dense Data

1. **Z-Pattern Reading:** Place critical actions in top-left
2. **F-Pattern:** Align data for left-edge scanning
3. **Whitespace Grouping:** Use 24px between logical sections
4. **Consistent Alignment:**
   - Text: Left-aligned
   - Numbers: Right-aligned
   - Status: Center-aligned with icon + text
   - Actions: Right-aligned

##### 6.4 Progressive Disclosure

**Strategies for High-Density Screens:**
- Expandable rows for detail views
- Hover-reveal secondary actions
- "Show more" for truncated content
- Drill-down navigation
- Keyboard shortcuts for power users

---

#### 7. Mouse-Optimized Interactions

##### 7.1 Hover States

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

##### 7.2 Right-Click Context Menus

**Implementation:**
- Trigger: Right-click (contextmenu event)
- Position: Offset 2px from cursor
- Close: Click outside, Escape key, or selection
- Items: 5-10 maximum (group with separators)

**Menu Items:**
- Primary action at top
- Destructive actions at bottom (with separator)
- Keyboard shortcuts displayed on right

##### 7.3 Selection Patterns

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

#### 8. Keyboard Navigation & Shortcuts

##### 8.1 Focus Indicators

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

##### 8.2 Navigation Patterns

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

##### 8.3 Recommended Keyboard Shortcuts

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

#### 9. Layout Examples by Platform

##### 9.1 Grafana-Inspired Layout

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

##### 9.2 AWS Console-Inspired Layout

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

##### 9.3 Vercel-Inspired Layout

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

#### 10. Implementation Checklist

##### Layout & Structure
- [ ] 8px base grid system implemented
- [ ] Side navigation: 240-280px expanded, 64-72px collapsed
- [ ] 12-column grid for main content
- [ ] Minimum 32px margins
- [ ] Responsive breakpoints defined for desktop sizes

##### Typography
- [ ] 14px base font size
- [ ] Type scale using 1.25 ratio
- [ ] Tabular nums for numerical data
- [ ] Proper font stack with fallbacks
- [ ] Letter spacing tuned for screen reading

##### Color System
- [ ] Complete dark theme palette
- [ ] Primary accent color (5-6 shades)
- [ ] Status colors (success, warning, danger, info)
- [ ] Data visualization palette
- [ ] WCAG 2.1 AA contrast compliance (4.5:1 text, 3:1 UI)

##### Components
- [ ] Buttons: 4 sizes (28px, 36px, 44px, 56px)
- [ ] Tables: 4 density modes
- [ ] Cards with consistent padding (16-24px)
- [ ] Inputs with focus states
- [ ] Tooltips with proper delays
- [ ] Dropdowns with keyboard navigation

##### Interactions
- [ ] Hover states on all interactive elements
- [ ] Right-click context menus
- [ ] Multi-select with checkboxes
- [ ] Loading states and skeletons
- [ ] Confirmation dialogs for destructive actions

##### Keyboard Support
- [ ] Visible focus indicators
- [ ] Logical tab order
- [ ] Arrow key navigation for lists
- [ ] Keyboard shortcuts documented
- [ ] Skip navigation link

---

#### 11. References & Resources

##### Design Systems Referenced
1. **AWS Cloudscape** - https://cloudscape.design
2. **Atlassian Design System** - https://atlassian.design
3. **Material UI** - https://mui.com
4. **Ant Design** - https://ant.design
5. **Shopify Polaris** - https://polaris.shopify.com
6. **Radix UI Colors** - https://radix-ui.com/colors
7. **Tailwind CSS** - https://tailwindcss.com

##### Research Sources
1. **Nielsen Norman Group** - https://nngroup.com
   - Fitts's Law applications
   - Keyboard accessibility
   - Confirmation dialog guidelines
   - Application design mistakes

2. **Refactoring UI** - https://refactoringui.com
   - Color palette building
   - Visual hierarchy

##### Platform Examples Analyzed
- Grafana Dashboards
- AWS Console / Cloudscape
- Azure Portal
- Datadog
- Vercel Dashboard
- GitHub Interface

---

#### 12. CSS Variables Reference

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

---

## Appendix: Source Documents

- `KDE_Plasma_Wayland_UI_Design_Specification.md`
- `docs/DESIGN_SYSTEM_QUICK_REFERENCE.md`
- `docs/DESKTOP_DASHBOARD_DESIGN_SPECIFICATION.md`

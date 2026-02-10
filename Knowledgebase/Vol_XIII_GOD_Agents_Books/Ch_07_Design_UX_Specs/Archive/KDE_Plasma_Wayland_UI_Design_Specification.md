# KDE Plasma Wayland UI Design Specification

## Comprehensive Design System for Breeze Theme

**Version:** 1.0  
**Based on:** KDE Plasma 6, Breeze Theme  
**Last Updated:** 2026-02-02

---

## 1. Overview

KDE Plasma 6 represents the latest generation of the KDE Plasma desktop environment, featuring Wayland as the default graphical session with X11 support secondary. The Breeze theme is the default visual style, characterized by:

- Clean, modern aesthetics with subtle gradients
- High contrast for accessibility
- Flexible theming system with light and dark variants
- Consistent visual language across applications
- Smooth animations and transitions
- Support for accent colors

---

## 2. Color Palette

### 2.1 Breeze Dark Theme Colors

#### Primary Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-primary` | 61, 174, 233 | `#3DAEE9` | Primary accent, selection, focus states |
| `--color-primary-hover` | 61, 174, 233 | `#3DAEE9` | Hover states (same as primary) |
| `--color-primary-active` | 29, 153, 243 | `#1D99F3` | Active/pressed states |

#### Background Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-window-bg` | 32, 35, 38 | `#202326` | Window background |
| `--color-view-bg` | 20, 22, 24 | `#141618` | View/Content area background |
| `--color-view-bg-alt` | 29, 31, 34 | `#1D1F22` | Alternate row background |
| `--color-button-bg` | 41, 44, 48 | `#292C30` | Button background |
| `--color-tooltip-bg` | 41, 44, 48 | `#292C30` | Tooltip background |
| `--color-header-bg` | 41, 44, 48 | `#292C30` | Header background |
| `--color-complementary-bg` | 32, 35, 38 | `#202326` | Complementary areas |

#### Surface Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-surface` | 41, 44, 48 | `#292C30` | Cards, panels, elevated surfaces |
| `--color-surface-alt` | 32, 35, 38 | `#202326` | Alternate surface |

#### Foreground/Text Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-text` | 252, 252, 252 | `#FCFCFC` | Primary text |
| `--color-text-inactive` | 161, 169, 177 | `#A1A9B1` | Inactive/disabled text |
| `--color-text-link` | 29, 153, 243 | `#1D99F3` | Links |
| `--color-text-visited` | 155, 89, 182 | `#9B59B6` | Visited links |

#### Semantic Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-success` | 39, 174, 96 | `#27AE60` | Success states |
| `--color-warning` | 246, 116, 0 | `#F67400` | Warning states |
| `--color-error` | 218, 68, 83 | `#DA4453` | Error states |
| `--color-info` | 61, 174, 233 | `#3DAEE9` | Info states |

#### Window Decoration Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-titlebar-active` | 39, 44, 49 | `#272C31` | Active window titlebar |
| `--color-titlebar-inactive` | 32, 36, 40 | `#202428` | Inactive window titlebar |
| `--color-frame` | 49, 54, 59 | `#31363B` | Window frame |

### 2.2 Breeze Light Theme Colors (Inferred from Dark)

#### Primary Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-primary` | 61, 174, 233 | `#3DAEE9` | Primary accent |
| `--color-primary-hover` | 61, 174, 233 | `#3DAEE9` | Hover states |
| `--color-primary-active` | 29, 153, 243 | `#1D99F3` | Active states |

#### Background Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-window-bg` | 239, 240, 241 | `#EFF0F1` | Window background |
| `--color-view-bg` | 252, 252, 252 | `#FCFCFC` | View/Content area (almost white) |
| `--color-view-bg-alt` | 246, 246, 246 | `#F6F6F6` | Alternate row background |
| `--color-button-bg` | 239, 240, 241 | `#EFF0F1` | Button background |
| `--color-tooltip-bg` | 49, 54, 59 | `#31363B` | Tooltip background (dark) |

#### Foreground/Text Colors
| Token | RGB Value | Hex | Usage |
|-------|-----------|-----|-------|
| `--color-text` | 35, 38, 41 | `#232629` | Primary text |
| `--color-text-inactive` | 112, 111, 110 | `#706F6E` | Inactive/disabled text |
| `--color-text-link` | 29, 153, 243 | `#1D99F3` | Links |

### 2.3 Accent Color Support

KDE Plasma supports user-selected accent colors. When enabled, the accent color replaces the default Breeze blue (`#3DAEE9`) throughout the interface.

---

## 3. Typography

### 3.1 Font Family

| Context | Font Family | Fallback |
|---------|-------------|----------|
| Primary UI | Noto Sans | "Open Sans", "Segoe UI", sans-serif |
| Monospace | Noto Mono | "Hack", "Consolas", monospace |

### 3.2 Font Sizes

Based on `Kirigami.Theme.defaultFont.pointSize` as the base unit:

| Element | Size (pt) | Size (px at 96 DPI) | Usage |
|---------|-----------|---------------------|-------|
| Heading Level 1 | 20pt | 27px | Page titles |
| Heading Level 2 | 16pt | 21px | Section headers |
| Heading Level 3 | 14pt | 19px | Sub-sections |
| Heading Level 4 | 12pt | 16px | Card titles |
| Body Text | 10pt | 13px | Default content |
| Small Text | 8pt | 11px | Captions, hints |

### 3.3 Font Weights

| Weight | Value | Usage |
|--------|-------|-------|
| Normal | 400 | Body text, labels |
| Semi-Bold | 600 | Emphasis, selected items |
| Bold | 700 | Headings, important text |

### 3.4 Line Heights

| Context | Line Height | Notes |
|---------|-------------|-------|
| Body text | 1.5 | Comfortable reading |
| Headings | 1.2 | Tighter for titles |
| Lists | 1.6 | Extra space for scanability |

---

## 4. Layout Principles

### 4.1 Grid System

Based on `Kirigami.Units.gridUnit` (typically 16px at standard DPI):

| Unit | Value | Usage |
|------|-------|-------|
| `gridUnit` | 16px | Base unit for all spacing |
| `smallSpacing` | 4px | Minimum spacing, borders |
| `largeSpacing` | 24px | Section spacing |

### 4.2 Spacing Scale

| Token | Value | Usage |
|-------|-------|-------|
| `--spacing-xs` | 4px | Tight spacing, icon gaps |
| `--spacing-sm` | 8px | Compact spacing |
| `--spacing-md` | 16px | Standard spacing (1 gridUnit) |
| `--spacing-lg` | 24px | Large spacing |
| `--spacing-xl` | 32px | Section margins |
| `--spacing-xxl` | 48px | Major section breaks |

### 4.3 Layout Margins

| Context | Margin | Notes |
|---------|--------|-------|
| Top-level windows | 10px | `Layout_TopLevelMarginWidth` |
| Child containers | 6px | `Layout_ChildMarginWidth` |
| Default spacing | 6px | Between elements |

### 4.4 Icon Sizes

| Size Token | Pixels | Usage |
|------------|--------|-------|
| `small` | 16px | List icons, inline actions |
| `smallMedium` | 22px | Toolbar buttons |
| `medium` | 32px | Dialog icons |
| `large` | 48px | Application icons |
| `huge` | 64px | Welcome pages |
| `enormous` | 128px | Hero images |

---

## 5. Component Styles

### 5.1 Buttons

#### Primary Button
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

#### Secondary Button
```css
.button-secondary {
  background-color: #292C30; /* Dark theme */
  color: #FCFCFC;
  border-radius: 4px;
  padding: 6px 16px;
  border: 1px solid transparent;
}
```

#### Button States
| State | Background | Border | Notes |
|-------|------------|--------|-------|
| Default | `--color-button-bg` | transparent | |
| Hover | `--color-button-bg` (lighter) | `--color-primary` | 20% lighter |
| Pressed | `--color-primary` | `--color-primary` | |
| Disabled | `--color-button-bg` | transparent | 50% opacity |
| Focus | `--color-button-bg` | `--color-primary` | 2px outline |

### 5.2 Cards

```css
.card {
  background-color: #292C30;
  border-radius: 5px;
  padding: 16px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
}
```

### 5.3 Input Fields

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

#### Frame Width: 6px (`LineEdit_FrameWidth`)

### 5.4 Checkboxes and Radio Buttons

| Property | Value |
|----------|-------|
| Size | 20px × 20px |
| Border Radius (Checkbox) | 4px (`Frame_FrameRadius - 1`) |
| Focus Margin | 2px |
| Item Spacing | 4px |

### 5.5 Tabs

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

### 5.6 Sliders

| Property | Value |
|----------|-------|
| Control Thickness | 20px |
| Groove Thickness | 6px |
| Tick Length | 8px |
| Tick Margin Width | 2px |

### 5.7 Progress Bars

| Property | Value |
|----------|-------|
| Thickness | 6px |
| Item Spacing | 4px |
| Busy Indicator Size | 14px |

### 5.8 Scrollbars

| Property | Value |
|----------|-------|
| Slider Width | 8px |
| Min Slider Height | 20px |
| Extend | 21px |
| No Button Height | 3px |

### 5.9 Tooltips

| Property | Value |
|----------|-------|
| Frame Width | 3px |
| Background (Dark) | `#292C30` |
| Background (Light) | `#31363B` |
| Text Color | `#FCFCFC` |

---

## 6. Acrylic/Glass Morphism Effects

### 6.1 Blur and Transparency

KDE Plasma uses the following blur and transparency values:

| Element | Blur Radius | Opacity | Notes |
|---------|-------------|---------|-------|
| Panel Background | 48px | 90% | `blurDeviation` = 12 |
| Dialog Background | 32px | 85% | |
| Tooltip | 16px | 95% | |
| Window Background | 0px | 100% | Solid unless configured |

### 6.2 Shadow System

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

### 6.3 Frame Radius

| Property | Value |
|----------|-------|
| Standard Frame Radius | 5px (`Frame_FrameRadius`) |
| CheckBox Radius | 4px (`Frame_FrameRadius - 1`) |
| Window Corner Radius | Scaled based on DPI |

---

## 7. Iconography

### 7.1 Icon Style

Breeze Icons follow these principles:

- **Style**: Flat, monochrome for symbolic icons; colorful for application icons
- **Base Grid**: 16×16px (small) to 128×128px (scalable)
- **Stroke Width**: 1.5px - 2px
- **Corner Radius**: 1-2px for square elements
- **Line Caps**: Rounded
- **Line Joins**: Rounded

### 7.2 Icon Naming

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

### 7.3 Icon Usage

- Small icons (16px): Lists, menus
- Medium icons (22px): Toolbars
- Large icons (32px): Dialogs
- Scalable: Application launchers

---

## 8. Window Decorations

### 8.1 Title Bar

| Property | Active Window | Inactive Window |
|----------|--------------|-----------------|
| Background | `#272C31` | `#202428` |
| Text Color | `#FCFCFC` | `#A1A9B1` |
| Button Size | 24px - 28px | 24px - 28px |
| Top Margin | Variable based on settings | |
| Bottom Margin | Variable based on settings | |
| Side Margin | Variable based on settings | |

### 8.2 Border Sizes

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

### 8.3 Button Specifications

| Button Type | Symbol | Behavior |
|-------------|--------|----------|
| Close | X | Close window |
| Maximize | □ | Maximize/Restore |
| Minimize | _ | Minimize window |
| Restore | □ (overlapping) | Restore from maximized |

### 8.4 Button Sizes

| Size | Calculation |
|------|-------------|
| Tiny | 1× gridUnit |
| Small | 1.5× gridUnit |
| Default | 2× gridUnit (32px) |
| Large | 2.5× gridUnit |
| Very Large | 3.5× gridUnit |

---

## 9. Animation and Transitions

### 9.1 Animation Duration

| Context | Duration | Notes |
|---------|----------|-------|
| Short | 100ms | Hover states, quick feedback |
| Medium | 150ms | Focus transitions |
| Long | 200ms | Window state changes |
| Custom | Factor × 100ms | Based on `AnimationDurationFactor` |

### 9.2 Easing Curves

| Context | Easing Function |
|---------|-----------------|
| Hover | `QEasingCurve::Linear` |
| Shadow Animation Active | `QEasingCurve::OutCubic` |
| Shadow Animation Inactive | `QEasingCurve::InCubic` |

### 9.3 Animation Types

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

### 9.4 Opacity Transitions

| State | Opacity Value |
|-------|--------------|
| Active window | 1.0 (100%) |
| Inactive window | 0.5 (50%) |
| Disabled element | 0.5 (50%) |

---

## 10. Plasma 6 Specific Features

### 10.1 Wayland Default Session

- Plasma 6 uses Wayland as the default session
- X11 support is secondary and will be removed in Plasma 6.8
- Enhanced support for HDR and color management
- Improved fractional scaling

### 10.2 Floating Panels

- Panels float by default in Plasma 6
- Can be configured with auto-hide mode
- Resizable, including conversion to dock mode

### 10.3 Accent Color System

Users can select custom accent colors that propagate throughout the interface:
- Selection highlights
- Focus indicators
- Progress bars
- Checkboxes and radio buttons
- Slider handles

### 10.4 Sound Theme

- Default sound theme: "Ocean"
- Replaces previous "Oxygen" sound theme

---

## 11. CSS/Tailwind Configuration

### 11.1 Tailwind Config (JavaScript)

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

### 11.2 CSS Variables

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

## 12. Implementation Guidelines

### 12.1 Color Sets

Kirigami uses different color sets for different contexts:

| Color Set | Usage | Dark Theme BG | Light Theme BG |
|-----------|-------|---------------|----------------|
| View | Item views, lists | `#141618` | `#FCFCFC` |
| Window | Windows, chrome areas | `#202326` | `#EFF0F1` |
| Button | Buttons | `#292C30` | `#EFF0F1` |
| Selection | Selected areas | `#3DAEE9` | `#3DAEE9` |
| Tooltip | Tooltips | `#292C30` | `#31363B` |
| Complementary | Complementary areas | `#202326` | `#31363B` |

### 12.2 Contrast Requirements

- Minimum contrast ratio: 4.5:1 for normal text
- Large text: 3:1 minimum
- UI components: 3:1 minimum

### 12.3 Responsive Considerations

- Use `gridUnit` as base for scalable spacing
- Support fractional scaling (125%, 150%, 175%, 200%)
- Test at multiple DPI settings

---

## 13. Resources

### 13.1 Official Documentation

- [KDE Human Interface Guidelines](https://develop.kde.org/hig/)
- [Kirigami Documentation](https://develop.kde.org/docs/getting-started/kirigami/)
- [Plasma Theme Tutorial](https://develop.kde.org/docs/plasma/theme/)
- [Breeze Icons](https://github.com/KDE/breeze-icons)

### 13.2 Source Repositories

- [breeze (Artwork & Styles)](https://github.com/KDE/breeze)
- [kirigami (UI Framework)](https://github.com/KDE/kirigami)
- [plasma-workspace](https://github.com/KDE/plasma-workspace)
- [breeze-icons](https://github.com/KDE/breeze-icons)

### 13.3 Tools

- **Kirigami Gallery**: Showcase of Kirigami components
- **Icon Explorer**: Browse Breeze icons (part of plasma-sdk)
- **Kontrast**: WCAG color contrast checker
- **Inkscape**: SVG editing with Plasma extensions

---

## 14. Changelog

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-02-02 | Initial specification based on KDE Plasma 6 and Breeze theme |

---

## License

This specification is based on the KDE Breeze theme which is licensed under:
- LGPL-2.0-or-later (for artwork and styles)
- GPL-2.0-or-later (for application styles)

---

*Note: This document was compiled from official KDE documentation, source code analysis, and the Breeze theme color files. For the most up-to-date information, always refer to the official KDE documentation at develop.kde.org.*

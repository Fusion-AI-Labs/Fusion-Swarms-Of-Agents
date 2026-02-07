import { createStore } from "/js/AlpineStore.js";

/**
 * Per-page Theme Customizer Store
 *
 * Manages page-scoped CSS variable overrides.
 * Each page gets its own localStorage key and CSS variable scope.
 * Variables are applied to the page's container element (not :root),
 * so changes only affect the active page.
 */

const STORAGE_PREFIX = "fusionPageTheme:";

// All customizable CSS variables grouped by section.
// These map to genui-* / infra-* CSS variables on the page container.
const PAGE_SECTIONS = [
  {
    id: "backgrounds",
    label: "Backgrounds",
    icon: "wallpaper",
    vars: [
      { key: "--pt-bg",         label: "Page Background",    fallback: "rgba(15, 23, 42, 0.95)" },
      { key: "--pt-bg-card",    label: "Card Background",    fallback: "rgba(30, 41, 59, 0.7)" },
      { key: "--pt-bg-card-hover", label: "Card Hover",      fallback: "rgba(30, 41, 59, 0.9)" },
      { key: "--pt-bg-surface", label: "Surface / Panel",    fallback: "rgba(15, 23, 42, 0.6)" },
      { key: "--pt-bg-header",  label: "Header Background",  fallback: "rgba(15, 23, 42, 0.8)" },
      { key: "--pt-bg-input",   label: "Input Background",   fallback: "rgba(15, 23, 42, 0.5)" },
    ],
  },
  {
    id: "cards",
    label: "Cards & Panels",
    icon: "dashboard",
    vars: [
      { key: "--pt-card-border",      label: "Card Border",         fallback: "rgba(255,255,255,0.08)" },
      { key: "--pt-card-radius",      label: "Card Radius",         fallback: "12px", type: "text" },
      { key: "--pt-card-shadow",      label: "Card Shadow",         fallback: "0 4px 24px rgba(0,0,0,0.3)", type: "text" },
      { key: "--pt-card-blur",        label: "Glass Blur",          fallback: "12px", type: "range", min: 0, max: 30, step: 1, unit: "px" },
      { key: "--pt-stat-icon-radius", label: "Stat Icon Radius",    fallback: "12px", type: "text" },
    ],
  },
  {
    id: "text",
    label: "Text & Fonts",
    icon: "text_fields",
    vars: [
      { key: "--pt-text",           label: "Primary Text",     fallback: "#e2e8f0" },
      { key: "--pt-text-secondary", label: "Secondary Text",   fallback: "#cbd5e1" },
      { key: "--pt-text-muted",     label: "Muted Text",       fallback: "#94a3b8" },
      { key: "--pt-text-heading",   label: "Heading Color",    fallback: "#f1f5f9" },
      { key: "--pt-font-size",      label: "Base Font Size",   fallback: "13px", type: "text" },
      { key: "--pt-font-heading",   label: "Heading Size",     fallback: "18px", type: "text" },
      { key: "--pt-font-family",    label: "Font Family",      fallback: "'Rubik', sans-serif", type: "text" },
    ],
  },
  {
    id: "colors",
    label: "Accent Colors",
    icon: "palette",
    vars: [
      { key: "--pt-primary",    label: "Primary Accent",   fallback: "#3b82f6" },
      { key: "--pt-accent",     label: "Secondary Accent", fallback: "#8b5cf6" },
      { key: "--pt-success",    label: "Success / Green",  fallback: "#10b981" },
      { key: "--pt-warning",    label: "Warning / Orange", fallback: "#f59e0b" },
      { key: "--pt-error",      label: "Error / Red",      fallback: "#ef4444" },
      { key: "--pt-info",       label: "Info / Cyan",      fallback: "#06b6d4" },
    ],
  },
  {
    id: "buttons",
    label: "Buttons & Tabs",
    icon: "smart_button",
    vars: [
      { key: "--pt-btn-bg",         label: "Button Background",    fallback: "rgba(59, 130, 246, 0.15)" },
      { key: "--pt-btn-text",       label: "Button Text",          fallback: "#93c5fd" },
      { key: "--pt-btn-border",     label: "Button Border",        fallback: "rgba(59, 130, 246, 0.3)" },
      { key: "--pt-btn-radius",     label: "Button Radius",        fallback: "8px", type: "text" },
      { key: "--pt-btn-hover-bg",   label: "Button Hover BG",      fallback: "rgba(59, 130, 246, 0.25)" },
      { key: "--pt-tab-active-bg",  label: "Active Tab BG",        fallback: "rgba(59, 130, 246, 0.2)" },
      { key: "--pt-tab-active-border", label: "Active Tab Border",  fallback: "#3b82f6" },
    ],
  },
  {
    id: "badges",
    label: "Badges & Status",
    icon: "label",
    vars: [
      { key: "--pt-badge-bg",      label: "Badge Background",   fallback: "rgba(59, 130, 246, 0.15)" },
      { key: "--pt-badge-text",    label: "Badge Text",         fallback: "#93c5fd" },
      { key: "--pt-badge-radius",  label: "Badge Radius",       fallback: "6px", type: "text" },
      { key: "--pt-badge-success-bg",  label: "Success Badge BG",  fallback: "rgba(16, 185, 129, 0.15)" },
      { key: "--pt-badge-warning-bg",  label: "Warning Badge BG",  fallback: "rgba(245, 158, 11, 0.15)" },
      { key: "--pt-badge-error-bg",    label: "Error Badge BG",    fallback: "rgba(239, 68, 68, 0.15)" },
    ],
  },
  {
    id: "borders",
    label: "Borders & Spacing",
    icon: "border_style",
    vars: [
      { key: "--pt-border",         label: "Border Color",     fallback: "rgba(255,255,255,0.08)" },
      { key: "--pt-border-hover",   label: "Border Hover",     fallback: "rgba(255,255,255,0.15)" },
      { key: "--pt-radius",         label: "Global Radius",    fallback: "12px", type: "text" },
      { key: "--pt-radius-sm",      label: "Small Radius",     fallback: "8px", type: "text" },
      { key: "--pt-gap",            label: "Grid Gap",         fallback: "16px", type: "text" },
      { key: "--pt-padding",        label: "Content Padding",  fallback: "20px", type: "text" },
    ],
  },
  {
    id: "effects",
    label: "Effects & Animation",
    icon: "auto_awesome",
    vars: [
      { key: "--pt-transition",     label: "Transition Speed",    fallback: "0.2s", type: "text" },
      { key: "--pt-hover-scale",    label: "Hover Scale",         fallback: "1.02", type: "range", min: 1.0, max: 1.1, step: 0.005 },
      { key: "--pt-glow-color",     label: "Glow / Focus Color",  fallback: "rgba(59,130,246,0.3)" },
      { key: "--pt-glow-spread",    label: "Glow Spread",         fallback: "0 0 20px", type: "text" },
    ],
  },
];

// Built-in per-page presets
const PAGE_PRESETS = [
  { id: "default",       label: "Default",        icon: "tune",          values: {} },
  { id: "midnight",      label: "Midnight",        icon: "nightlight",    values: {
    "--pt-bg": "rgba(8, 12, 24, 0.97)", "--pt-bg-card": "rgba(15, 25, 50, 0.75)",
    "--pt-primary": "#4f8ff7", "--pt-accent": "#7c5cfc", "--pt-border": "rgba(79,143,247,0.12)",
    "--pt-card-shadow": "0 4px 30px rgba(0,0,0,0.5)", "--pt-glow-color": "rgba(79,143,247,0.25)",
  }},
  { id: "emerald",       label: "Emerald",         icon: "eco",           values: {
    "--pt-bg": "rgba(5, 20, 15, 0.97)", "--pt-bg-card": "rgba(10, 40, 30, 0.7)",
    "--pt-primary": "#10b981", "--pt-accent": "#34d399", "--pt-border": "rgba(16,185,129,0.12)",
    "--pt-btn-bg": "rgba(16,185,129,0.15)", "--pt-btn-text": "#6ee7b7",
  }},
  { id: "crimson",       label: "Crimson",         icon: "local_fire_department", values: {
    "--pt-bg": "rgba(20, 5, 5, 0.97)", "--pt-bg-card": "rgba(45, 15, 15, 0.7)",
    "--pt-primary": "#ef4444", "--pt-accent": "#f87171", "--pt-border": "rgba(239,68,68,0.12)",
    "--pt-btn-bg": "rgba(239,68,68,0.15)", "--pt-btn-text": "#fca5a5",
  }},
  { id: "amber",         label: "Amber",           icon: "wb_sunny",      values: {
    "--pt-bg": "rgba(20, 15, 5, 0.97)", "--pt-bg-card": "rgba(45, 35, 15, 0.7)",
    "--pt-primary": "#f59e0b", "--pt-accent": "#fbbf24", "--pt-border": "rgba(245,158,11,0.12)",
    "--pt-btn-bg": "rgba(245,158,11,0.15)", "--pt-btn-text": "#fcd34d",
  }},
  { id: "matrix",        label: "Matrix",          icon: "terminal",      values: {
    "--pt-bg": "rgba(2, 8, 2, 0.98)", "--pt-bg-card": "rgba(5, 20, 5, 0.75)",
    "--pt-primary": "#00ff41", "--pt-accent": "#00cc33", "--pt-text": "#00ff41",
    "--pt-text-secondary": "#00cc33", "--pt-border": "rgba(0,255,65,0.1)",
    "--pt-btn-bg": "rgba(0,255,65,0.1)", "--pt-btn-text": "#00ff41",
    "--pt-font-family": "'Roboto Mono', monospace",
  }},
  { id: "ocean",         label: "Ocean",           icon: "water",         values: {
    "--pt-bg": "rgba(5, 15, 25, 0.97)", "--pt-bg-card": "rgba(10, 30, 50, 0.7)",
    "--pt-primary": "#06b6d4", "--pt-accent": "#22d3ee", "--pt-border": "rgba(6,182,212,0.12)",
    "--pt-btn-bg": "rgba(6,182,212,0.15)", "--pt-btn-text": "#67e8f9",
  }},
];

const model = {
  isOpen: false,
  activeSection: "backgrounds",
  activePreset: "default",
  currentPage: null,
  sections: PAGE_SECTIONS,
  presets: PAGE_PRESETS,

  // Internal: stored overrides per page { pageId: { varKey: value } }
  _overrides: {},

  init() {
    // Load all page overrides from localStorage
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key && key.startsWith(STORAGE_PREFIX)) {
          const pageId = key.slice(STORAGE_PREFIX.length);
          const data = JSON.parse(localStorage.getItem(key));
          this._overrides[pageId] = data.values || {};
          if (data.preset) this._presetByPage = this._presetByPage || {};
          if (data.preset) (this._presetByPage || {})[pageId] = data.preset;
        }
      }
    } catch (e) {
      console.error("[PageTheme] Failed to load stored themes", e);
    }
  },

  // Open the customizer for a specific page
  open(pageId) {
    this.currentPage = pageId;
    this.isOpen = true;
    this.activePreset = this._getPreset(pageId);
    this._applyToContainer(pageId);
  },

  close() {
    this.isOpen = false;
  },

  toggle(pageId) {
    if (this.isOpen && this.currentPage === pageId) {
      this.close();
    } else {
      this.open(pageId);
    }
  },

  // Get the current value of a CSS variable for the active page
  getValue(varKey) {
    if (!this.currentPage) return null;
    const overrides = this._overrides[this.currentPage];
    return overrides ? overrides[varKey] || null : null;
  },

  // Set a CSS variable for the active page
  setValue(varKey, value) {
    if (!this.currentPage) return;
    if (!this._overrides[this.currentPage]) this._overrides[this.currentPage] = {};
    this._overrides[this.currentPage][varKey] = value;
    this.activePreset = "custom";
    this._applyToContainer(this.currentPage);
    this._persist(this.currentPage);
  },

  // Apply a preset to the active page
  applyPreset(presetId) {
    if (!this.currentPage) return;
    const preset = PAGE_PRESETS.find(p => p.id === presetId);
    if (!preset) return;
    this._overrides[this.currentPage] = { ...preset.values };
    this.activePreset = presetId;
    this._applyToContainer(this.currentPage);
    this._persist(this.currentPage);
  },

  // Reset page to defaults
  resetPage() {
    if (!this.currentPage) return;
    this._overrides[this.currentPage] = {};
    this.activePreset = "default";
    this._removeFromContainer(this.currentPage);
    this._persist(this.currentPage);
  },

  // Export current page theme as JSON
  exportTheme() {
    if (!this.currentPage) return;
    const data = {
      pageId: this.currentPage,
      preset: this.activePreset,
      values: this._overrides[this.currentPage] || {},
      exportedAt: new Date().toISOString(),
    };
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `theme-${this.currentPage}-${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
  },

  // Import theme from JSON
  importTheme(file) {
    if (!this.currentPage || !file) return;
    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        const data = JSON.parse(e.target.result);
        if (data.values && typeof data.values === "object") {
          this._overrides[this.currentPage] = data.values;
          this.activePreset = data.preset || "custom";
          this._applyToContainer(this.currentPage);
          this._persist(this.currentPage);
        }
      } catch (err) {
        console.error("[PageTheme] Import failed:", err);
      }
    };
    reader.readAsText(file);
  },

  // Apply CSS variables to the page container element
  _applyToContainer(pageId) {
    const container = document.querySelector(`[data-page-theme="${pageId}"]`);
    if (!container) return;
    const overrides = this._overrides[pageId] || {};
    for (const [key, value] of Object.entries(overrides)) {
      if (value) container.style.setProperty(key, value);
    }
  },

  // Remove all custom CSS variables from the page container
  _removeFromContainer(pageId) {
    const container = document.querySelector(`[data-page-theme="${pageId}"]`);
    if (!container) return;
    for (const section of PAGE_SECTIONS) {
      for (const v of section.vars) {
        container.style.removeProperty(v.key);
      }
    }
  },

  // Apply stored theme when a page initializes
  applyStored(pageId) {
    this.currentPage = pageId;
    this._applyToContainer(pageId);
  },

  _getPreset(pageId) {
    try {
      const raw = localStorage.getItem(STORAGE_PREFIX + pageId);
      if (raw) {
        const data = JSON.parse(raw);
        return data.preset || "default";
      }
    } catch (_) {}
    return "default";
  },

  _persist(pageId) {
    try {
      localStorage.setItem(STORAGE_PREFIX + pageId, JSON.stringify({
        preset: this.activePreset,
        values: this._overrides[pageId] || {},
      }));
    } catch (e) {
      console.error("[PageTheme] Persist failed:", e);
    }
  },
};

export const store = createStore("pageTheme", model);

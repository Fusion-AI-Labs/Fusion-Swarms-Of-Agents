import { createStore } from "/js/AlpineStore.js";

const STORAGE_KEY = "fusionThemeCustom";

// All customizable CSS variables grouped by section
const SECTIONS = [
  {
    id: "backgrounds",
    label: "Backgrounds",
    icon: "wallpaper",
    vars: [
      { key: "--color-background",      label: "App Background",      fallback: "#131313" },
      { key: "--color-chat-background",  label: "Chat Background",     fallback: "#2d2d2d" },
      { key: "--color-panel",            label: "Panel / Sidebar",     fallback: "#1a1a1a" },
      { key: "--color-input",            label: "Input Field",         fallback: "#131313" },
      { key: "--color-input-focus",      label: "Input Focus",         fallback: "#101010" },
    ],
  },
  {
    id: "messages",
    label: "Chat Messages",
    icon: "chat_bubble",
    vars: [
      { key: "--color-message-bg",           label: "Creator Message BG",      fallback: "#2d2d2d" },
      { key: "--color-agent-message-bg",     label: "Agent Message BG",     fallback: "transparent",         type: "text" },
      { key: "--color-agent-response-bg",    label: "Agent Response BG",    fallback: "rgba(45,45,45,0.3)", type: "text" },
      { key: "--color-message-border",       label: "Message Border Color", fallback: "#444444" },
      { key: "--message-border-width",       label: "Border Thickness",     fallback: "1px",   type: "text" },
      { key: "--message-border-radius",      label: "Corner Rounding",      fallback: "12px",  type: "text" },
      { key: "--agent-message-border-radius",label: "Agent Corner Rounding",fallback: "8px",   type: "text" },
      { key: "--color-message-text",         label: "Message Text",         fallback: "#e0e0e0" },
      { key: "--message-padding",            label: "Message Padding",      fallback: "0.9rem", type: "text" },
    ],
  },
  {
    id: "text",
    label: "Text & Fonts",
    icon: "text_fields",
    vars: [
      { key: "--color-text",             label: "Primary Text",        fallback: "#ffffff" },
      { key: "--color-text-muted",       label: "Muted Text",          fallback: "#d4d4d4" },
    ],
  },
  {
    id: "accents",
    label: "Accents & Highlights",
    icon: "palette",
    vars: [
      { key: "--color-primary",          label: "Primary Accent",      fallback: "#737a81" },
      { key: "--color-secondary",        label: "Secondary Accent",    fallback: "#656565" },
      { key: "--color-accent",           label: "Danger / Accent",     fallback: "#cf6679" },
      { key: "--color-highlight",        label: "Highlight / Active",  fallback: "#2b5ab9" },
    ],
  },
  {
    id: "borders",
    label: "Borders & Dividers",
    icon: "border_style",
    vars: [
      { key: "--color-border",           label: "Border Color",        fallback: "#444444" },
      { key: "--border-radius",          label: "Global Radius",       fallback: "1.125rem", type: "text" },
    ],
  },
  {
    id: "sizing",
    label: "Font Sizing",
    icon: "format_size",
    vars: [
      { key: "--font-size-small",    label: "Small",   fallback: "0.8rem", type: "text" },
      { key: "--font-size-smaller",  label: "Smaller", fallback: "0.9rem", type: "text" },
      { key: "--font-size-normal",   label: "Normal",  fallback: "1rem",   type: "text" },
      { key: "--font-size-large",    label: "Large",   fallback: "1.2rem", type: "text" },
    ],
  },
  {
    id: "spacing",
    label: "Spacing",
    icon: "space_bar",
    vars: [
      { key: "--spacing-xxs", label: "XXS", fallback: "0.15rem",   type: "text" },
      { key: "--spacing-xs",  label: "XS",  fallback: "0.3125rem", type: "text" },
      { key: "--spacing-sm",  label: "SM",  fallback: "0.625rem",  type: "text" },
      { key: "--spacing-md",  label: "MD",  fallback: "1.25rem",   type: "text" },
      { key: "--spacing-lg",  label: "LG",  fallback: "2rem",      type: "text" },
    ],
  },
];

// Preset themes
const PRESETS = [
  {
    id: "default-dark",
    label: "Default Dark",
    icon: "dark_mode",
    values: {}, // Empty = resets to CSS defaults
  },
  {
    id: "midnight-blue",
    label: "Midnight Blue",
    icon: "nightlight",
    values: {
      "--color-background": "#0b1120",
      "--color-chat-background": "#111827",
      "--color-panel": "#0f1729",
      "--color-message-bg": "#1e293b",
      "--color-agent-message-bg": "rgba(30,41,59,0.5)",
      "--color-agent-response-bg": "rgba(30,41,59,0.6)",
      "--color-message-border": "#1e3a5f",
      "--message-border-radius": "12px",
      "--agent-message-border-radius": "8px",
      "--message-border-width": "1px",
      "--color-input": "#0b1120",
      "--color-border": "#1e3a5f",
      "--color-highlight": "#3b82f6",
      "--color-primary": "#60a5fa",
      "--color-accent": "#f472b6",
    },
  },
  {
    id: "emerald",
    label: "Emerald Forest",
    icon: "forest",
    values: {
      "--color-background": "#0a1210",
      "--color-chat-background": "#111f1a",
      "--color-panel": "#0d1915",
      "--color-message-bg": "#1a2e26",
      "--color-agent-message-bg": "rgba(26,46,38,0.5)",
      "--color-agent-response-bg": "rgba(26,46,38,0.6)",
      "--color-message-border": "#1a3d30",
      "--message-border-radius": "12px",
      "--agent-message-border-radius": "8px",
      "--message-border-width": "1px",
      "--color-input": "#0a1210",
      "--color-border": "#1a3d30",
      "--color-highlight": "#10b981",
      "--color-primary": "#34d399",
      "--color-accent": "#f59e0b",
    },
  },
  {
    id: "sunset",
    label: "Sunset Amber",
    icon: "wb_twilight",
    values: {
      "--color-background": "#1a0f0a",
      "--color-chat-background": "#2a1810",
      "--color-panel": "#1f1410",
      "--color-message-bg": "#352218",
      "--color-agent-message-bg": "rgba(53,34,24,0.5)",
      "--color-agent-response-bg": "rgba(53,34,24,0.6)",
      "--color-message-border": "#4a2f1e",
      "--message-border-radius": "12px",
      "--agent-message-border-radius": "8px",
      "--message-border-width": "1px",
      "--color-input": "#1a0f0a",
      "--color-border": "#4a2f1e",
      "--color-highlight": "#f59e0b",
      "--color-primary": "#fbbf24",
      "--color-accent": "#ef4444",
    },
  },
  {
    id: "purple-haze",
    label: "Purple Haze",
    icon: "auto_awesome",
    values: {
      "--color-background": "#110e1a",
      "--color-chat-background": "#1a1528",
      "--color-panel": "#151020",
      "--color-message-bg": "#241e35",
      "--color-agent-message-bg": "rgba(36,30,53,0.5)",
      "--color-agent-response-bg": "rgba(36,30,53,0.6)",
      "--color-message-border": "#3b2d5e",
      "--message-border-radius": "14px",
      "--agent-message-border-radius": "10px",
      "--message-border-width": "1px",
      "--color-input": "#110e1a",
      "--color-border": "#3b2d5e",
      "--color-highlight": "#8b5cf6",
      "--color-primary": "#a78bfa",
      "--color-accent": "#ec4899",
    },
  },
  {
    id: "ocean-teal",
    label: "Ocean Teal",
    icon: "waves",
    values: {
      "--color-background": "#0a1214",
      "--color-chat-background": "#111d22",
      "--color-panel": "#0d171b",
      "--color-message-bg": "#1a2c33",
      "--color-agent-message-bg": "rgba(26,44,51,0.5)",
      "--color-agent-response-bg": "rgba(26,44,51,0.6)",
      "--color-message-border": "#1a3d45",
      "--message-border-radius": "12px",
      "--agent-message-border-radius": "8px",
      "--message-border-width": "1px",
      "--color-input": "#0a1214",
      "--color-border": "#1a3d45",
      "--color-highlight": "#06b6d4",
      "--color-primary": "#22d3ee",
      "--color-accent": "#f43f5e",
    },
  },
];

const model = {
  // State
  isOpen: false,
  activeSection: "backgrounds",
  customValues: {},    // { "--color-background": "#1a1a1a", ... }
  activePreset: "default-dark",
  _initialized: false,

  // Data
  sections: SECTIONS,
  presets: PRESETS,

  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.load();
    this.applyAll();
  },

  // --- Toggle panel ---
  toggle() {
    this.isOpen = !this.isOpen;
  },

  open() { this.isOpen = true; },
  close() { this.isOpen = false; },

  // --- Get current value for a variable ---
  getValue(varKey) {
    if (this.customValues[varKey]) return this.customValues[varKey];
    // Read from computed style
    const computed = getComputedStyle(document.documentElement).getPropertyValue(varKey).trim();
    if (computed) return computed;
    // Fall back to the defined fallback from SECTIONS
    for (const section of SECTIONS) {
      for (const v of section.vars) {
        if (v.key === varKey) return v.fallback || "";
      }
    }
    return "";
  },

  // --- Set a single variable ---
  setValue(varKey, value) {
    this.customValues[varKey] = value;
    document.documentElement.style.setProperty(varKey, value);
    this.activePreset = "custom";
    this.save();
  },

  // --- Apply a preset ---
  applyPreset(presetId) {
    const preset = PRESETS.find(p => p.id === presetId);
    if (!preset) return;

    // Clear all custom values first
    this.resetToDefaults(false);

    // Apply preset values
    if (Object.keys(preset.values).length > 0) {
      for (const [key, val] of Object.entries(preset.values)) {
        this.customValues[key] = val;
        document.documentElement.style.setProperty(key, val);
      }
    }

    this.activePreset = presetId;
    this.save();
  },

  // --- Apply all stored custom values to DOM ---
  applyAll() {
    for (const [key, val] of Object.entries(this.customValues)) {
      if (val) document.documentElement.style.setProperty(key, val);
    }
  },

  // --- Reset everything to CSS defaults ---
  resetToDefaults(doSave = true) {
    // Remove all inline style properties we set
    const allVarKeys = SECTIONS.flatMap(s => s.vars.map(v => v.key));
    for (const key of allVarKeys) {
      document.documentElement.style.removeProperty(key);
    }
    this.customValues = {};
    this.activePreset = "default-dark";
    if (doSave) this.save();
  },

  // --- Persistence ---
  save() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify({
        customValues: this.customValues,
        activePreset: this.activePreset,
      }));
    } catch (_) { /* ignore */ }
  },

  load() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return;
      const data = JSON.parse(raw);
      if (data.customValues && typeof data.customValues === "object") {
        this.customValues = data.customValues;
      }
      if (data.activePreset) {
        this.activePreset = data.activePreset;
      }
    } catch (_) { /* ignore */ }
  },

  // --- Export / Import ---
  exportTheme() {
    const json = JSON.stringify({ customValues: this.customValues, activePreset: this.activePreset }, null, 2);
    const blob = new Blob([json], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = "fusion-theme.json";
    a.click();
    URL.revokeObjectURL(url);
  },

  importTheme(fileInput) {
    const file = fileInput.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        const data = JSON.parse(e.target.result);
        if (data.customValues) {
          this.resetToDefaults(false);
          this.customValues = data.customValues;
          this.activePreset = data.activePreset || "custom";
          this.applyAll();
          this.save();
        }
      } catch (_) { /* invalid json */ }
    };
    reader.readAsText(file);
  },
};

export const store = createStore("themeCustomizer", model);

// Apply saved theme immediately on module load (don't wait for Alpine x-init)
// This prevents flash of unstyled content before the component mounts
try {
  const raw = localStorage.getItem(STORAGE_KEY);
  if (raw) {
    const data = JSON.parse(raw);
    if (data.customValues && typeof data.customValues === "object") {
      for (const [key, val] of Object.entries(data.customValues)) {
        if (val) document.documentElement.style.setProperty(key, val);
      }
    }
  }
} catch (_) { /* ignore */ }

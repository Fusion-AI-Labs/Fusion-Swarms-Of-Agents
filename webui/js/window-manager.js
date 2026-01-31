import { createStore } from "/js/AlpineStore.js";

const STORAGE_KEY = "dashWindowRect";
const MIN_W = 420;
const MIN_H = 320;
const SNAP_THRESHOLD = 20;
const TITLEBAR_H = 38;
const MOBILE_BREAKPOINT = 768;
const TABLET_BREAKPOINT = 1024;

const model = {
  // State
  isOpen: false,
  x: 0,
  y: 0,
  width: 800,
  height: 600,
  isDragging: false,
  isResizing: false,
  resizeDirection: null,
  isMaximized: false,
  isMobile: false,
  isTablet: false,

  // Internal
  _preMaxRect: null,
  _startX: 0,
  _startY: 0,
  _startRect: null,
  _moveFn: null,
  _upFn: null,
  _initialized: false,
  _resizeObserver: null,

  init() {
    if (this._initialized) return;
    this._initialized = true;
    this._checkBreakpoint();
    this.loadRect();

    // Listen for viewport resize
    window.addEventListener("resize", () => {
      this._checkBreakpoint();
      if (this.isOpen) this._clampToPanel();
    });
  },

  // --- Breakpoint detection ---
  _checkBreakpoint() {
    const w = window.innerWidth;
    this.isMobile = w < MOBILE_BREAKPOINT;
    this.isTablet = w >= MOBILE_BREAKPOINT && w < TABLET_BREAKPOINT;
  },

  // --- Panel reference ---
  _getPanel() {
    return document.getElementById("right-panel");
  },

  _getPanelRect() {
    const panel = this._getPanel();
    if (!panel) return { w: 800, h: 600 };
    return { w: panel.clientWidth, h: panel.clientHeight };
  },

  // --- Compute centered default rect ---
  defaultRect() {
    const { w: pw, h: ph } = this._getPanelRect();

    if (this.isMobile) {
      return { x: 0, y: 0, width: pw, height: ph };
    }
    if (this.isTablet) {
      const pad = 16;
      return { x: pad, y: pad, width: pw - pad * 2, height: ph - pad * 2 };
    }

    // Desktop: 85% of panel, centered
    const ratio = 0.85;
    const w = Math.min(Math.max(Math.round(pw * ratio), MIN_W), pw - 32);
    const h = Math.min(Math.max(Math.round(ph * ratio), MIN_H), ph - 32);
    const x = Math.round((pw - w) / 2);
    const y = Math.round((ph - h) / 2);
    return { x, y, width: w, height: h };
  },

  // --- Clamp window to stay within panel after resize ---
  _clampToPanel() {
    if (this.isMobile) {
      const { w: pw, h: ph } = this._getPanelRect();
      this.x = 0; this.y = 0; this.width = pw; this.height = ph;
      return;
    }
    const { w: pw, h: ph } = this._getPanelRect();
    // Keep at least 80px visible
    if (this.x + this.width < 80) this.x = 80 - this.width;
    if (this.x > pw - 80) this.x = pw - 80;
    if (this.y < 0) this.y = 0;
    if (this.y > ph - TITLEBAR_H) this.y = ph - TITLEBAR_H;
    // If maximized, re-maximize to new panel size
    if (this.isMaximized) {
      this.x = 4; this.y = 4;
      this.width = pw - 8; this.height = ph - 8;
    }
  },

  // --- Actions ---

  open() {
    if (this.isOpen) return;
    this.isOpen = true;
    this._checkBreakpoint();
    // If no saved rect or mobile, use default centered position
    if (this.isMobile || !localStorage.getItem(STORAGE_KEY)) {
      const d = this.defaultRect();
      this.x = d.x; this.y = d.y;
      this.width = d.width; this.height = d.height;
    } else {
      this._clampToPanel();
    }
  },

  close() {
    this.isOpen = false;
    this.isMaximized = false;
    const nav = typeof Alpine !== "undefined" && Alpine.store("dashboardNav");
    if (nav) nav.navigate("chat");
  },

  maximize() {
    if (this.isMobile) return; // Already fills screen
    if (this.isMaximized) { this.restore(); return; }
    this._preMaxRect = { x: this.x, y: this.y, width: this.width, height: this.height };
    const { w: pw, h: ph } = this._getPanelRect();
    this.x = 4; this.y = 4;
    this.width = pw - 8; this.height = ph - 8;
    this.isMaximized = true;
    this.saveRect();
  },

  restore() {
    if (this._preMaxRect) {
      this.x = this._preMaxRect.x; this.y = this._preMaxRect.y;
      this.width = this._preMaxRect.width; this.height = this._preMaxRect.height;
      this._preMaxRect = null;
    }
    this.isMaximized = false;
    this.saveRect();
  },

  // --- Center the window ---
  center() {
    const d = this.defaultRect();
    this.x = d.x; this.y = d.y;
    this.width = d.width; this.height = d.height;
    this.isMaximized = false;
    this.saveRect();
  },

  // --- Drag ---

  startDrag(e) {
    if (this.isMobile || this.isMaximized) return;
    if (e.target.closest && e.target.closest("button")) return;
    e.preventDefault();
    this.isDragging = true;
    this._startX = e.clientX; this._startY = e.clientY;
    this._startRect = { x: this.x, y: this.y };

    this._moveFn = (ev) => this._onDragMove(ev);
    this._upFn = () => this._onDragEnd();
    document.addEventListener("pointermove", this._moveFn);
    document.addEventListener("pointerup", this._upFn);
    document.body.style.userSelect = "none";
    document.body.style.cursor = "grabbing";
  },

  _onDragMove(e) {
    if (!this.isDragging || !this._startRect) return;
    const dx = e.clientX - this._startX;
    const dy = e.clientY - this._startY;
    let nx = this._startRect.x + dx;
    let ny = this._startRect.y + dy;

    const { w: pw, h: ph } = this._getPanelRect();
    // Clamp: keep at least 80px visible, title bar on screen
    nx = Math.max(-this.width + 80, Math.min(nx, pw - 80));
    ny = Math.max(0, Math.min(ny, ph - TITLEBAR_H));

    // Center snap
    const cx = Math.round((pw - this.width) / 2);
    const cy = Math.round((ph - this.height) / 2);
    if (Math.abs(nx - cx) < SNAP_THRESHOLD) nx = cx;
    if (Math.abs(ny - cy) < SNAP_THRESHOLD) ny = cy;

    this.x = nx; this.y = ny;
  },

  _onDragEnd() {
    this.isDragging = false;
    this._startRect = null;
    document.removeEventListener("pointermove", this._moveFn);
    document.removeEventListener("pointerup", this._upFn);
    document.body.style.userSelect = "";
    document.body.style.cursor = "";
    this.saveRect();
  },

  // --- Resize ---

  startResize(e, direction) {
    if (this.isMobile || this.isMaximized) return;
    e.preventDefault(); e.stopPropagation();
    this.isResizing = true;
    this.resizeDirection = direction;
    this._startX = e.clientX; this._startY = e.clientY;
    this._startRect = { x: this.x, y: this.y, width: this.width, height: this.height };

    this._moveFn = (ev) => this._onResizeMove(ev);
    this._upFn = () => this._onResizeEnd();
    document.addEventListener("pointermove", this._moveFn);
    document.addEventListener("pointerup", this._upFn);
    document.body.style.userSelect = "none";
  },

  _onResizeMove(e) {
    if (!this.isResizing || !this._startRect) return;
    const dx = e.clientX - this._startX;
    const dy = e.clientY - this._startY;
    const s = this._startRect;
    const dir = this.resizeDirection;
    let nx = s.x, ny = s.y, nw = s.width, nh = s.height;

    if (dir.includes("e")) nw = Math.max(MIN_W, s.width + dx);
    if (dir.includes("w")) { const pw = s.width - dx; if (pw >= MIN_W) { nw = pw; nx = s.x + dx; } }
    if (dir.includes("s")) nh = Math.max(MIN_H, s.height + dy);
    if (dir.includes("n")) { const ph = s.height - dy; if (ph >= MIN_H) { nh = ph; ny = s.y + dy; } }

    // Clamp within panel
    const pr = this._getPanelRect();
    if (nx < 0) { nw += nx; nx = 0; }
    if (ny < 0) { nh += ny; ny = 0; }
    if (nx + nw > pr.w) nw = pr.w - nx;
    if (ny + nh > pr.h) nh = pr.h - ny;
    nw = Math.max(MIN_W, nw); nh = Math.max(MIN_H, nh);

    this.x = nx; this.y = ny; this.width = nw; this.height = nh;
  },

  _onResizeEnd() {
    this.isResizing = false;
    this.resizeDirection = null;
    this._startRect = null;
    document.removeEventListener("pointermove", this._moveFn);
    document.removeEventListener("pointerup", this._upFn);
    document.body.style.userSelect = "";
    this.saveRect();
  },

  // --- Persistence ---

  saveRect() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify({
        x: Math.round(this.x), y: Math.round(this.y),
        width: Math.round(this.width), height: Math.round(this.height),
        isMaximized: this.isMaximized
      }));
    } catch (_) { /* quota exceeded or private browsing */ }
  },

  loadRect() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return;
      const s = JSON.parse(raw);
      if (s && typeof s.width === "number" && s.width >= MIN_W && s.height >= MIN_H) {
        this.x = s.x; this.y = s.y;
        this.width = s.width; this.height = s.height;
        if (s.isMaximized) this.isMaximized = true;
      }
    } catch (_) { /* corrupted data */ }
  },
};

export const store = createStore("windowManager", model);

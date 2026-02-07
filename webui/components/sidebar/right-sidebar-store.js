import { createStore } from "/js/AlpineStore.js";

const STORAGE_KEY = "rightSidebarOpen";

const model = {
  isOpen: true,
  width: 280,

  init() {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved !== null) this.isOpen = saved === "true";
    } catch (_) {}
  },

  toggle() {
    this.isOpen = !this.isOpen;
    this._persist();
  },

  open() {
    this.isOpen = true;
    this._persist();
  },

  close() {
    this.isOpen = false;
    this._persist();
  },

  _persist() {
    try { localStorage.setItem(STORAGE_KEY, String(this.isOpen)); } catch (_) {}
  }
};

export const store = createStore("rightSidebar", model);

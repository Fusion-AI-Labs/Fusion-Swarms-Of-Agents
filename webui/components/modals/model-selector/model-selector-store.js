import { createStore } from "/js/AlpineStore.js";
import { store as settingsStore } from "/components/settings/settings-store.js";

const ROLE_KEYS = {
  chat:      { model: "chat_model_name",    provider: "chat_model_provider" },
  utility:   { model: "util_model_name",     provider: "util_model_provider" },
  browser:   { model: "browser_model_name",  provider: "browser_model_provider" },
  embedding: { model: "embed_model_name",    provider: "embed_model_provider" },
};

const ROLE_LABELS = {
  chat: "Chat",
  utility: "Utility",
  browser: "Browser",
  embedding: "Embedding",
};

const model = {
  role: null,
  ollamaModels: [],
  ollamaLoading: true,
  ollamaError: null,
  search: "",
  currentModel: "",
  checkedModel: "",
  checkedProvider: "",

  get title() {
    return "Select " + (ROLE_LABELS[this.role] || "") + " Model";
  },

  get filteredOllamaModels() {
    if (!this.search) return this.ollamaModels;
    const q = this.search.toLowerCase();
    return this.ollamaModels.filter(m => m.name.toLowerCase().includes(q));
  },

  get providerModelGroups() {
    const all = Alpine.store("providersStore")?.models || [];
    const q = this.search ? this.search.toLowerCase() : "";
    const filtered = q
      ? all.filter(m => m.name.toLowerCase().includes(q) || (m.provider || "").toLowerCase().includes(q))
      : all;
    const groups = {};
    for (const m of filtered) {
      const p = m.provider || "Unknown";
      if (!groups[p]) groups[p] = [];
      groups[p].push(m);
    }
    return groups;
  },

  get providerGroupEntries() {
    return Object.entries(this.providerModelGroups);
  },

  get hasProviderModels() {
    return this.providerGroupEntries.length > 0;
  },

  get hasSelection() {
    return this.checkedModel.length > 0;
  },

  // Synchronous init — sets role + current model immediately
  openSync(role, currentModelName) {
    this.role = role;
    this.currentModel = currentModelName || "";
    this.checkedModel = currentModelName || "";
    this.checkedProvider = "";
    this.search = "";
    this.ollamaModels = [];
    this.ollamaLoading = true;
    this.ollamaError = null;
  },

  // Async part — called from x-init in modal HTML after it mounts
  async loadModels() {
    if (!settingsStore.settings) {
      settingsStore.onOpen();
    }
    try {
      const res = await fetch("http://localhost:11434/api/tags");
      if (!res.ok) throw new Error("Ollama HTTP " + res.status);
      const data = await res.json();
      this.ollamaModels = data.models || [];
    } catch (e) {
      this.ollamaError = e.message || "Could not reach Ollama";
      this.ollamaModels = [];
    } finally {
      this.ollamaLoading = false;
    }
  },

  check(modelName, providerName) {
    this.checkedModel = modelName;
    this.checkedProvider = providerName || "ollama";
  },

  isChecked(modelName) {
    return this.checkedModel === modelName;
  },

  isCurrent(modelName) {
    return this.currentModel === modelName;
  },

  async applySelection() {
    if (!this.checkedModel) return;
    const keys = ROLE_KEYS[this.role];
    if (!keys) return;

    if (!settingsStore.settings) {
      await settingsStore.onOpen();
    }
    settingsStore.settings[keys.model] = this.checkedModel;
    settingsStore.settings[keys.provider] = this.checkedProvider;

    const saved = await settingsStore.saveSettings();
    if (saved) {
      document.dispatchEvent(new CustomEvent("model-selector-changed", {
        detail: { role: this.role, model: this.checkedModel, provider: this.checkedProvider }
      }));
    }
    window.closeModal();
  },

  cleanup() {
    this.role = null;
    this.ollamaModels = [];
    this.ollamaError = null;
    this.search = "";
    this.currentModel = "";
    this.checkedModel = "";
    this.checkedProvider = "";
  },
};

const store = createStore("modelSelectorStore", model);
export { store };

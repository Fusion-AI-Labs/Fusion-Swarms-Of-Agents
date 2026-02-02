import { createStore } from "/js/AlpineStore.js";
import { store as settingsStore } from "/components/settings/settings-store.js";

// Role → settings keys
const ROLE_KEYS = {
  chat:      { provider: "chat_model_provider",    apiBase: "chat_model_api_base" },
  utility:   { provider: "util_model_provider",     apiBase: "util_model_api_base" },
  browser:   { provider: "browser_model_provider",  apiBase: "browser_model_api_base" },
  embedding: { provider: "embed_model_provider",    apiBase: "embed_model_api_base" },
};

const ROLE_LABELS = {
  chat: "Chat",
  utility: "Utility",
  browser: "Browser",
  embedding: "Embedding",
};

// Well-known default API base URLs for providers (from model_providers.yaml)
const PROVIDER_DEFAULTS = {
  a0_venice:       { url: "https://api.fusion-swarms.ai/venice/v1", port: "443" },
  anthropic:       { url: "https://api.anthropic.com",           port: "443" },
  azure:           { url: "",                                     port: "443" },
  bedrock:         { url: "",                                     port: "443" },
  cerebras:        { url: "https://api.cerebras.ai/v1",          port: "443" },
  cohere:          { url: "https://api.cohere.com/v1",           port: "443" },
  cometapi:        { url: "",                                     port: "443" },
  databricks:      { url: "",                                     port: "443" },
  deepseek:        { url: "https://api.deepseek.com",            port: "443" },
  github_copilot:  { url: "",                                     port: "443" },
  google:          { url: "https://generativelanguage.googleapis.com", port: "443" },
  groq:            { url: "https://api.groq.com/openai/v1",      port: "443" },
  huggingface:     { url: "https://api-inference.huggingface.co", port: "443" },
  kimi:            { url: "https://api.moonshot.ai/v1",           port: "443" },
  lm_studio:       { url: "http://localhost:1234/v1",            port: "1234" },
  meta:            { url: "https://api.llama.com/v1",            port: "443" },
  microsoft:       { url: "",                                     port: "443" },
  mistral:         { url: "https://api.mistral.ai/v1",           port: "443" },
  moonshot:        { url: "https://api.moonshot.ai/v1",           port: "443" },
  nvidia:          { url: "https://integrate.api.nvidia.com/v1",  port: "443" },
  ollama:          { url: "http://localhost:11434",               port: "11434" },
  openai:          { url: "https://api.openai.com/v1",           port: "443" },
  openrouter:      { url: "https://openrouter.ai/api/v1",        port: "443" },
  perplexity:      { url: "https://api.perplexity.ai",           port: "443" },
  qwen:            { url: "https://dashscope.aliyuncs.com/compatible-mode/v1", port: "443" },
  sambanova:       { url: "https://api.sambanova.ai/v1",         port: "443" },
  tencent:         { url: "https://api.hunyuan.cloud.tencent.com/v1", port: "443" },
  together:        { url: "https://api.together.xyz/v1",         port: "443" },
  upstage:         { url: "https://api.upstage.ai/v1/solar",     port: "443" },
  venice:          { url: "https://api.venice.ai/api/v1",        port: "443" },
  voyage:          { url: "https://api.voyageai.com/v1",         port: "443" },
  xai:             { url: "https://api.x.ai/v1",                 port: "443" },
  yi:              { url: "https://api.lingyiwanwu.com/v1",      port: "443" },
  zai:             { url: "https://api.z.ai/api/paas/v4",        port: "443" },
  zai_coding:      { url: "https://api.z.ai/api/coding/paas/v4", port: "443" },
  other:           { url: "",                                     port: "" },
};

const model = {
  role: null,
  search: "",
  currentProvider: "",
  checkedProvider: "",

  // Auto-filled from provider defaults & bridged key
  autoUrl: "",
  autoPort: "",
  autoKey: "",
  autoKeyMasked: true,

  get title() {
    return "Select " + (ROLE_LABELS[this.role] || "") + " Provider";
  },

  // Get the provider list from settingsStore.additional
  get providerList() {
    if (!settingsStore.additional) return [];
    if (this.role === "embedding") {
      return settingsStore.additional.embedding_providers || [];
    }
    return settingsStore.additional.chat_providers || [];
  },

  get filteredProviders() {
    const list = this.providerList;
    const sorted = [...list].sort((a, b) => a.label.localeCompare(b.label));
    if (!this.search) return sorted;
    const q = this.search.toLowerCase();
    return sorted.filter(p => p.label.toLowerCase().includes(q) || p.value.toLowerCase().includes(q));
  },

  get hasSelection() {
    return this.checkedProvider.length > 0;
  },

  openSync(role, currentProviderName) {
    this.role = role;
    this.currentProvider = currentProviderName || "";
    this.checkedProvider = currentProviderName || "";
    this.search = "";
    this.autoUrl = "";
    this.autoPort = "";
    this.autoKey = "";
    this.autoKeyMasked = true;

    // Pre-fill auto fields for current provider
    if (currentProviderName) {
      this._fillAutoFields(currentProviderName);
    }
  },

  async ensureSettings() {
    if (!settingsStore.settings) {
      await settingsStore.onOpen();
    }
  },

  check(providerValue) {
    this.checkedProvider = providerValue;
    this._fillAutoFields(providerValue);
  },

  _fillAutoFields(providerValue) {
    // Default URL/port from known providers
    const defaults = PROVIDER_DEFAULTS[providerValue];
    if (defaults) {
      this.autoUrl = defaults.url;
      this.autoPort = defaults.port;
    } else {
      this.autoUrl = "";
      this.autoPort = "";
    }

    // Bridge the API key from settingsStore.settings.api_keys
    const keys = settingsStore.settings?.api_keys;
    if (keys && keys[providerValue]) {
      this.autoKey = keys[providerValue];
    } else {
      this.autoKey = "";
    }
    this.autoKeyMasked = true;
  },

  isChecked(providerValue) {
    return this.checkedProvider === providerValue;
  },

  isCurrent(providerValue) {
    return this.currentProvider === providerValue;
  },

  toggleKeyVisibility() {
    this.autoKeyMasked = !this.autoKeyMasked;
  },

  get displayKey() {
    if (!this.autoKey) return "(not set)";
    if (this.autoKey === "************") return "(set in settings)";
    if (this.autoKeyMasked) {
      // Show first 4 and last 4 chars
      if (this.autoKey.length > 12) {
        return this.autoKey.slice(0, 4) + "..." + this.autoKey.slice(-4);
      }
      return "****";
    }
    return this.autoKey;
  },

  async applySelection() {
    if (!this.checkedProvider) return;
    const keys = ROLE_KEYS[this.role];
    if (!keys) return;

    await this.ensureSettings();

    settingsStore.settings[keys.provider] = this.checkedProvider;

    // Set api_base if we have a URL and the provider needs it
    if (this.autoUrl) {
      settingsStore.settings[keys.apiBase] = this.autoUrl;
    }

    const saved = await settingsStore.saveSettings();
    if (saved) {
      document.dispatchEvent(new CustomEvent("provider-selector-changed", {
        detail: { role: this.role, provider: this.checkedProvider }
      }));
    }
    window.closeModal();
  },

  // Open the API Keys settings page for this provider
  openApiKeySettings() {
    window.closeModal();
    // Open settings modal to the external tab (API keys)
    settingsStore.open("external");
  },

  cleanup() {
    this.role = null;
    this.search = "";
    this.currentProvider = "";
    this.checkedProvider = "";
    this.autoUrl = "";
    this.autoPort = "";
    this.autoKey = "";
    this.autoKeyMasked = true;
  },
};

const store = createStore("providerSelectorStore", model);
export { store };

import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

// Card metadata: abbreviation, gradient, text color, icon (material symbol), description
const PROVIDER_META = {
  a0_venice:      { abbr: "FV",   grad: "linear-gradient(135deg, #6C3483 0%, #8E44AD 100%)", fg: "#fff",    icon: null,         desc: "Fusion Swarms Venice.ai bridge. Custom routing for Venice models." },
  anthropic:      { abbr: "Anth", grad: "linear-gradient(135deg, #D4A574 0%, #B8956B 100%)", fg: "#1a1a1a", icon: null,         desc: "Claude 3 Opus, Sonnet, and Haiku models. Excellent for long context and reasoning." },
  azure:          { abbr: "Az",   grad: "linear-gradient(135deg, #0078D4 0%, #005A9E 100%)", fg: "#fff",    icon: null,         desc: "OpenAI models hosted on Microsoft Azure. Enterprise-grade SLA and compliance." },
  bedrock:        { abbr: "AWS",  grad: "linear-gradient(135deg, #FF9900 0%, #E68A00 100%)", fg: "#1a1a1a", icon: null,         desc: "AWS Bedrock: managed access to foundation models from multiple providers." },
  cerebras:       { abbr: "CB",   grad: "linear-gradient(135deg, #FF5C35 0%, #E04420 100%)", fg: "#fff",    icon: null,         desc: "Cerebras wafer-scale inference. Ultra-fast throughput for large models." },
  cohere:         { abbr: "Co",   grad: "linear-gradient(135deg, #39594D 0%, #4A7C6F 100%)", fg: "#D4F935", icon: null,         desc: "Command R and Embed models. Strong performance on RAG and embedding tasks." },
  cometapi:       { abbr: "CM",   grad: "linear-gradient(135deg, #5B2C6F 0%, #7D3C98 100%)", fg: "#fff",    icon: null,         desc: "CometAPI provider. Custom model endpoint integration." },
  databricks:     { abbr: "DB",   grad: "linear-gradient(135deg, #FF3621 0%, #CF2B1A 100%)", fg: "#fff",    icon: null,         desc: "Databricks DBRX and hosted models. Unified analytics and AI platform." },
  deepseek:       { abbr: "DS",   grad: "linear-gradient(135deg, #1A5CFF 0%, #0D47A1 100%)", fg: "#fff",    icon: null,         desc: "DeepSeek V3 and Coder models. Strong coding and reasoning performance." },
  github_copilot: { abbr: "GH",   grad: "linear-gradient(135deg, #24292E 0%, #1B1F23 100%)", fg: "#fff",    icon: null,         desc: "GitHub Copilot chat models. Integrated AI coding assistant." },
  google:         { abbr: "G",    grad: "linear-gradient(135deg, #4285F4 0%, #3367D6 100%)", fg: "#fff",    icon: null,         desc: "Gemini Pro, Flash, and Ultra models. Multimodal AI from Google." },
  groq:           { abbr: "G",    grad: "linear-gradient(135deg, #F55036 0%, #E03A1F 100%)", fg: "#fff",    icon: null,         desc: "Ultra-fast inference with LPU technology. Mixtral and Llama at blazing speed." },
  huggingface:    { abbr: "HF",   grad: "linear-gradient(135deg, #FFD21E 0%, #F0C000 100%)", fg: "#1a1a1a", icon: null,         desc: "HuggingFace Inference API. Access thousands of open-source models." },
  kimi:           { abbr: "Ki",   grad: "linear-gradient(135deg, #1a1a2e 0%, #16213e 100%)", fg: "#3daee9", icon: "nightlight", desc: "Kimi AI assistant. Long-context Chinese and English language models." },
  lm_studio:      { abbr: "LM",   grad: "linear-gradient(135deg, #2D2D2D 0%, #1a1a1a 100%)", fg: "#4FC3F7", icon: "terminal",   desc: "LM Studio local server. Run open-source models on your hardware." },
  meta:           { abbr: "M",    grad: "linear-gradient(135deg, #0668E1 0%, #0050B5 100%)", fg: "#fff",    icon: null,         desc: "Meta Llama API. Direct access to Llama 3 and Code Llama models." },
  microsoft:      { abbr: "MS",   grad: "linear-gradient(135deg, #00A4EF 0%, #0078D4 100%)", fg: "#fff",    icon: null,         desc: "Microsoft Azure AI models. Phi, MAI, and custom fine-tuned models." },
  mistral:        { abbr: "Mi",   grad: "linear-gradient(135deg, #FF7000 0%, #E06000 100%)", fg: "#fff",    icon: null,         desc: "Mistral Large, Medium, Small. European AI with strong multilingual support." },
  moonshot:       { abbr: null,    grad: "linear-gradient(135deg, #1a1a2e 0%, #16213e 100%)", fg: "#3daee9", icon: "nightlight", desc: "Kimi K2.5 models with 256K context. Strong Chinese and English tasks." },
  nvidia:         { abbr: "NV",   grad: "linear-gradient(135deg, #76B900 0%, #5C9200 100%)", fg: "#fff",    icon: null,         desc: "NVIDIA NIM endpoints. GPU-optimized inference for Llama, Mistral, and more." },
  ollama:         { abbr: null,    grad: "linear-gradient(135deg, #FF6B6B 0%, #FF8E53 100%)", fg: "#fff",    icon: "computer",   desc: "Local LLM inference. Llama 3, Mistral, Phi-3 models on your hardware." },
  openai:         { abbr: "OAI",  grad: "linear-gradient(135deg, #10A37F 0%, #1a7f64 100%)", fg: "#fff",    icon: null,         desc: "GPT-4, GPT-4 Turbo, GPT-3.5 Turbo models. Primary chat completions provider." },
  openrouter:     { abbr: "OR",   grad: "linear-gradient(135deg, #6366F1 0%, #4F46E5 100%)", fg: "#fff",    icon: null,         desc: "OpenRouter: unified API to 100+ models from multiple providers." },
  perplexity:     { abbr: "PP",   grad: "linear-gradient(135deg, #20B2AA 0%, #178F89 100%)", fg: "#fff",    icon: null,         desc: "Perplexity Sonar models. Search-augmented generation with citations." },
  qwen:           { abbr: "Qw",   grad: "linear-gradient(135deg, #6236FF 0%, #4A1FE0 100%)", fg: "#fff",    icon: null,         desc: "Qwen (Alibaba) models. Strong multilingual and coding capabilities." },
  sambanova:      { abbr: "SN",   grad: "linear-gradient(135deg, #E8490F 0%, #C43A0C 100%)", fg: "#fff",    icon: null,         desc: "Sambanova RDU-powered inference. High-throughput model serving." },
  tencent:        { abbr: "Tc",   grad: "linear-gradient(135deg, #00A3FF 0%, #0080CC 100%)", fg: "#fff",    icon: null,         desc: "Tencent Hunyuan models. Large-scale Chinese AI with multimodal support." },
  together:       { abbr: "TG",   grad: "linear-gradient(135deg, #0EA5E9 0%, #0284C7 100%)", fg: "#fff",    icon: null,         desc: "Together AI: fast inference for open-source models. Llama, Mixtral, SDXL." },
  upstage:        { abbr: "Up",   grad: "linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%)", fg: "#fff",    icon: null,         desc: "Upstage Solar models. Document AI and chat with strong Korean support." },
  venice:         { abbr: "Ve",   grad: "linear-gradient(135deg, #8B5CF6 0%, #7C3AED 100%)", fg: "#fff",    icon: null,         desc: "Venice.ai: privacy-first AI with uncensored open-source models." },
  voyage:         { abbr: "Vo",   grad: "linear-gradient(135deg, #14B8A6 0%, #0D9488 100%)", fg: "#fff",    icon: null,         desc: "Voyage AI embeddings. State-of-the-art retrieval and similarity search." },
  xai:            { abbr: "xAI",  grad: "linear-gradient(135deg, #1DA1F2 0%, #0D8ECF 100%)", fg: "#fff",    icon: null,         desc: "Grok models from xAI. Real-time knowledge and witty reasoning." },
  yi:             { abbr: "Yi",   grad: "linear-gradient(135deg, #8B5CF6 0%, #6D28D9 100%)", fg: "#fff",    icon: null,         desc: "Yi (01.AI) models. Bilingual Chinese-English with strong reasoning." },
  zai:            { abbr: "Z",    grad: "linear-gradient(135deg, #EC4899 0%, #DB2777 100%)", fg: "#fff",    icon: null,         desc: "Z.AI general-purpose models. Cloud AI inference platform." },
  zai_coding:     { abbr: "Zc",   grad: "linear-gradient(135deg, #EC4899 0%, #BE185D 100%)", fg: "#fff",    icon: null,         desc: "Z.AI Coding models. Specialized code generation and analysis." },
  other:          { abbr: "?",    grad: "linear-gradient(135deg, #6B7280 0%, #4B5563 100%)", fg: "#fff",    icon: "settings",   desc: "Custom OpenAI-compatible provider. Configure your own endpoint." },
};

const providersStoreModel = {
  _initialized: false,
  _refreshTimer: null,

  // State
  providers: [],          // from /api/providers/status — real status per provider
  health: [],             // from /api/providers/health — real health checks
  failover: { chains: [], auto_failover: true },
  routerConfig: { preference: "auto", rules: [] },
  providerUrls: {},       // from /api/providers/urls — real links per provider
  detectedModels: {},     // from /api/providers/all-models — { provider: [{name, ...}] }
  activeTab: "providers",
  selectedProvider: null,
  loading: true,
  error: null,

  // Test results per provider: { [id]: { status, latency_ms, error, testing } }
  testResults: {},

  // Install progress: { providerId, model, status, message }
  installProgress: null,

  // Lifecycle
  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.refresh();
    this._loadUrls();
    this._loadAllModels();
    this._refreshTimer = setInterval(() => this.refresh(), 30000);
  },

  destroy() {
    if (this._refreshTimer) clearInterval(this._refreshTimer);
    this._refreshTimer = null;
    this._initialized = false;
  },

  async refresh() {
    try {
      const results = await Promise.allSettled([
        this._fetch("/api/providers/status"),
        this._fetch("/api/providers/health"),
        this._fetch("/api/providers/failover"),
        this._fetch("/api/providers/router"),
      ]);

      if (results[0].status === "fulfilled") this.providers = results[0].value.providers || [];
      if (results[1].status === "fulfilled") this.health = results[1].value.checks || [];
      if (results[2].status === "fulfilled") this.failover = results[2].value;
      if (results[3].status === "fulfilled") this.routerConfig = results[3].value;

      this.loading = false;
      this.error = null;
    } catch (e) {
      this.error = e.message;
      this.loading = false;
    }
  },

  async _loadUrls() {
    try {
      const data = await this._fetch("/api/providers/urls");
      this.providerUrls = data.providers || {};
    } catch (e) {
      console.warn("Failed to load provider URLs:", e);
    }
  },

  async _loadAllModels() {
    try {
      const data = await this._fetch("/api/providers/all-models");
      this.detectedModels = data.providers || {};
    } catch (e) {
      console.warn("Failed to load all-models:", e);
    }
  },

  async _fetch(url) {
    const res = await fetchApi(url, { method: "GET", headers: { "Content-Type": "application/json" } });
    if (!res || !res.ok) throw new Error(`HTTP ${res?.status || 'unknown'}`);
    return await res.json();
  },

  // --- Actions ---

  async toggleProvider(id) {
    try {
      const res = await fetchApi(`/api/providers/${encodeURIComponent(id)}/toggle`, { method: "POST" });
      if (!res || !res.ok) return;
      const data = await res.json();
      const prov = this.providers.find(p => p.name === id || p.id === id);
      if (prov) prov.enabled = data.enabled;
    } catch (e) {
      console.error("toggleProvider error:", e);
    }
  },

  async testProvider(id) {
    this.testResults = { ...this.testResults, [id]: { testing: true, status: null, latency_ms: null, error: null } };
    try {
      const res = await fetchApi(`/api/providers/${encodeURIComponent(id)}/test`, { method: "POST" });
      if (!res || !res.ok) {
        this.testResults = { ...this.testResults, [id]: { testing: false, status: "error", error: `HTTP ${res?.status || 'unknown'}` } };
        return;
      }
      const data = await res.json();
      this.testResults = { ...this.testResults, [id]: { testing: false, ...data } };
      const prov = this.providers.find(p => p.name === id || p.id === id);
      if (prov && data.status === "ok") {
        prov.status = "ok";
        prov.latency = data.latency_ms;
      }
    } catch (e) {
      this.testResults = { ...this.testResults, [id]: { testing: false, status: "error", error: e.message } };
    }
  },

  async installModel(providerId, modelName) {
    this.installProgress = { providerId, model: modelName, status: "pulling", message: "Starting..." };
    try {
      const res = await fetchApi(`/api/providers/${encodeURIComponent(providerId)}/install-model`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ model: modelName }),
      });
      if (!res || !res.ok) {
        this.installProgress = { providerId, model: modelName, status: "error", message: `HTTP ${res?.status || 'unknown'}` };
        return;
      }
      const data = await res.json();
      this.installProgress = { providerId, model: modelName, status: data.status, message: data.message };
      if (data.status === "ok" || data.status === "cloud") {
        setTimeout(() => { this.installProgress = null; }, 5000);
        // Refresh models after install
        this._loadAllModels();
      }
    } catch (e) {
      this.installProgress = { providerId, model: modelName, status: "error", message: e.message };
    }
  },

  async fetchProviderModels(id) {
    try {
      const res = await fetchApi(`/api/providers/${encodeURIComponent(id)}/models`, { method: "GET" });
      if (!res || !res.ok) return [];
      const data = await res.json();
      return data.models || [];
    } catch (e) {
      return [];
    }
  },

  async testAllProviders() {
    const cards = this.allProviderCards.filter(c => c.enabled !== false);
    for (const card of cards) {
      await this.testProvider(card.id);
    }
  },

  async saveRouterConfig() {
    try {
      await fetchApi("/api/providers/router", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(this.routerConfig),
      });
    } catch (e) {
      console.error("saveRouterConfig error:", e);
    }
  },

  async saveFailoverConfig() {
    try {
      await fetchApi("/api/providers/failover", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(this.failover),
      });
    } catch (e) {
      console.error("saveFailoverConfig error:", e);
    }
  },

  // --- URL helpers ---

  getProviderUrl(id, type) {
    // type: "website" | "apiKey" | "docs" | "models" | "pricing"
    return this.providerUrls?.[id]?.[type] || "";
  },

  // UI helpers
  setTab(tab) { this.activeTab = tab; },
  selectProvider(name) { this.selectedProvider = name; },

  // Computed
  get connectedProviders() {
    return this.providers.filter(p => p.status === "connected" || p.status === "ok").length;
  },

  get onlineCount() {
    return this.providers.filter(p => p.status === "ok" || p.has_api_key).length;
  },

  get modelCount() {
    // Real count from detected models
    let total = 0;
    for (const key of Object.keys(this.detectedModels)) {
      total += (this.detectedModels[key] || []).length;
    }
    return total || this.providers.reduce((sum, p) => sum + (p.model_count || 0), 0);
  },

  get avgLatency() {
    const withLatency = this.health.filter(h => h.latency_ms);
    if (!withLatency.length) return "-";
    const avg = Math.round(withLatency.reduce((s, h) => s + h.latency_ms, 0) / withLatency.length);
    return avg + "ms";
  },

  // Flatten all detected models into a single list for the model browser
  get allDetectedModels() {
    const list = [];
    for (const [provider, models] of Object.entries(this.detectedModels)) {
      for (const m of models) {
        list.push({
          name: m.name || m.id || String(m),
          provider,
          source: m.source || "detected",
          owned_by: m.owned_by || "",
          capabilities: m.capabilities || {},
          size: m.size || null,
        });
      }
    }
    return list;
  },

  get tierGroups() {
    const groups = {};
    for (const p of this.providers) {
      const tier = p.tier || "unknown";
      if (!groups[tier]) groups[tier] = [];
      groups[tier].push(p);
    }
    return groups;
  },

  getTierLabel(tier) {
    const labels = {
      major: "Major Cloud", challenger: "Challenger", speed: "Speed/Infra",
      aggregator: "Aggregator", regional: "Regional", local: "Local",
    };
    return labels[tier] || tier;
  },

  getStatusIcon(status) {
    if (status === "connected" || status === "ok") return "check_circle";
    if (status === "error") return "error";
    return "help";
  },

  getStatusClass(status) {
    if (status === "connected" || status === "ok") return "provider-status-ok";
    if (status === "error") return "provider-status-error";
    return "provider-status-unknown";
  },

  // Build card list from YAML chat_providers + metadata
  get allProviderCards() {
    const settingsStore = Alpine.store("settingsStore");
    const chatProviders = settingsStore?.additional?.chat_providers || [];
    if (!chatProviders.length) {
      return Object.keys(PROVIDER_META)
        .filter(k => k !== "other")
        .sort((a, b) => (PROVIDER_META[a].abbr || a).localeCompare(PROVIDER_META[b].abbr || b, undefined, { sensitivity: "base" }))
        .map(k => this._buildCard(k, PROVIDER_META[k].desc?.split(".")[0] || k))
        .concat([this._buildCard("other", "Other OpenAI compatible")]);
    }
    return chatProviders
      .sort((a, b) => a.label.localeCompare(b.label))
      .map(p => this._buildCard(p.value, p.label));
  },

  _buildCard(id, label) {
    const meta = PROVIDER_META[id] || PROVIDER_META.other;
    const live = this.providers.find(p => p.name === id || p.id === id);
    const status = live?.status || "unknown";
    // Real model count from auto-detection
    const detectedForProvider = this.detectedModels?.[id] || [];
    const modelCount = detectedForProvider.length || live?.model_count || null;
    const latency = live?.latency ?? live?.avg_latency ?? null;
    const enabled = live?.enabled !== undefined ? live.enabled : true;
    const hasKey = live?.has_api_key ?? null;
    const testResult = this.testResults?.[id] || null;
    const urls = this.providerUrls?.[id] || {};
    return {
      id,
      label,
      abbr:        meta.abbr,
      grad:        meta.grad,
      fg:          meta.fg,
      icon:        meta.icon,
      desc:        meta.desc,
      status,
      online:      status === "ok" || (hasKey === true),
      offline:     status === "error",
      hasKey,
      modelCount,
      latencyMs:   latency ? Math.round(latency) + "ms" : null,
      enabled,
      toggleActive: enabled,
      testResult,
      urls,
    };
  },
};

const store = createStore("providersStore", providersStoreModel);
export { store };

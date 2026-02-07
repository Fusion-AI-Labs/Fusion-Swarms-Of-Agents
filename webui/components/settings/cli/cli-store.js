import * as api from "/js/api.js";

export const store = Alpine.store("cliStore", {
  // State
  status: null,
  providers: [],
  providerModels: {},      // { provider_name: [model, ...] }
  selectedModels: {},       // { provider_name: [model_id, ...] }
  agents: { active: [], history: [] },
  book: { chapters: [], todos: [], metadata: {} },
  traffic: { stats: {}, recent: [], anomalies: [] },
  config: {},
  antiGaming: { enabled: false, total_violations: 0, rules_active: 0 },
  antiGamingViolations: [],
  antiGamingRiskScores: [],
  antiGamingRules: [],
  dispatchStatus: { active_dispatches: 0, budget_ok: true, hourly_cost: 0, hourly_cost_limit: 1, total_dispatches: 0 },
  dispatchHistory: [],
  activeSection: "providers",
  isLoading: false,
  error: null,
  expandedProviders: {},    // { provider_name: bool } — which dropdowns are open
  modelFilter: "",          // Text filter for models
  ollamaRefreshing: false,
  antiGamingScanning: false,

  // Initialization
  async init() {
    await this.fetchAll();
  },

  async fetchAll() {
    this.isLoading = true;
    this.error = null;
    try {
      await Promise.all([
        this.fetchStatus(),
        this.fetchProviders(),
        this.fetchProviderModels(),
        this.fetchBook(),
        this.fetchTraffic(),
        this.fetchConfig(),
        this.fetchAgents(),
        this.fetchDispatchStatus(),
        this.fetchDispatchHistory(),
        this.fetchAntiGaming(),
      ]);
    } catch (e) {
      this.error = e.message || "Failed to load CLI Monitor data";
    } finally {
      this.isLoading = false;
    }
  },

  async fetchStatus() {
    try {
      const resp = await api.fetchApi("/api/cli/status");
      this.status = await resp.json();
    } catch (e) {
      this.status = { running: false, error: e.message };
    }
  },

  async fetchProviders() {
    try {
      const resp = await api.fetchApi("/api/cli/providers");
      const data = await resp.json();
      this.providers = data.providers || [];
    } catch (e) {
      this.providers = [];
    }
  },

  async fetchProviderModels() {
    try {
      const resp = await api.fetchApi("/api/cli/providers/models");
      const data = await resp.json();
      this.providerModels = data.providers || {};
      this.selectedModels = data.selected || {};
    } catch (e) {
      this.providerModels = {};
      this.selectedModels = {};
    }
  },

  async testProvider(name) {
    try {
      const resp = await api.fetchApi(`/api/cli/providers/${name}/test`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
      const result = await resp.json();
      const idx = this.providers.findIndex((p) => p.provider === name);
      if (idx >= 0) {
        this.providers[idx].test_result = result;
      }
      return result;
    } catch (e) {
      return { success: false, error: e.message };
    }
  },

  // Model selection management
  isModelSelected(provider, modelId) {
    const sel = this.selectedModels[provider];
    if (!sel || !Array.isArray(sel)) return false;
    return sel.includes(modelId);
  },

  toggleModel(provider, modelId) {
    if (!this.selectedModels[provider]) {
      this.selectedModels[provider] = [];
    }
    const arr = this.selectedModels[provider];
    const idx = arr.indexOf(modelId);
    if (idx >= 0) {
      arr.splice(idx, 1);
    } else {
      arr.push(modelId);
    }
    // Auto-save selection
    this.saveModelSelection(provider, [...arr]);
  },

  selectAllModels(provider) {
    const models = this.providerModels[provider] || [];
    this.selectedModels[provider] = models.map((m) => m.id);
    this.saveModelSelection(provider, [...this.selectedModels[provider]]);
  },

  deselectAllModels(provider) {
    this.selectedModels[provider] = [];
    this.saveModelSelection(provider, []);
  },

  async saveModelSelection(provider, modelIds) {
    try {
      await api.fetchApi("/api/cli/providers/models/select", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ [provider]: modelIds }),
      });
    } catch (e) {
      console.error("Failed to save model selection:", e);
    }
  },

  getFilteredModels(provider) {
    const models = this.providerModels[provider] || [];
    if (!this.modelFilter) return models;
    const q = this.modelFilter.toLowerCase();
    return models.filter(
      (m) =>
        m.id.toLowerCase().includes(q) ||
        m.name.toLowerCase().includes(q) ||
        (m.family && m.family.toLowerCase().includes(q))
    );
  },

  getSelectedCount(provider) {
    const sel = this.selectedModels[provider];
    return sel && Array.isArray(sel) ? sel.length : 0;
  },

  getModelCount(provider) {
    const models = this.providerModels[provider];
    return models ? models.length : 0;
  },

  toggleProviderExpand(provider) {
    this.expandedProviders[provider] = !this.expandedProviders[provider];
  },

  isProviderExpanded(provider) {
    return !!this.expandedProviders[provider];
  },

  async refreshOllama() {
    this.ollamaRefreshing = true;
    try {
      await api.fetchApi("/api/cli/providers/ollama/refresh", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
      await this.fetchProviderModels();
    } catch (e) {
      console.error("Failed to refresh Ollama:", e);
    } finally {
      this.ollamaRefreshing = false;
    }
  },

  // Book
  async fetchBook() {
    try {
      const resp = await api.fetchApi("/api/cli/book");
      this.book = await resp.json();
    } catch (e) {
      this.book = { chapters: [], todos: [] };
    }
  },

  async fetchBookTodos() {
    try {
      const resp = await api.fetchApi("/api/cli/book/todos");
      const data = await resp.json();
      this.book.todos = data.todos || [];
    } catch (e) {
      /* ignore */
    }
  },

  async markTodoDone(id, resolution) {
    try {
      await api.fetchApi(`/api/cli/book/todos/${id}/done`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ resolution: resolution || "Done" }),
      });
      await this.fetchBook();
    } catch (e) {
      console.error("Failed to mark todo done:", e);
    }
  },

  async searchBook(query) {
    try {
      const resp = await api.fetchApi("/api/cli/book/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query }),
      });
      const data = await resp.json();
      return data.results || [];
    } catch (e) {
      return [];
    }
  },

  // Agents
  async fetchAgents() {
    try {
      const resp = await api.fetchApi("/api/cli/agents");
      this.agents = await resp.json();
    } catch (e) {
      this.agents = { active: [], history: [] };
    }
  },

  async dispatchAgent(provider, task) {
    try {
      const resp = await api.fetchApi("/api/cli/agents/dispatch", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ provider, task }),
      });
      const result = await resp.json();
      await Promise.all([this.fetchAgents(), this.fetchDispatchStatus()]);
      return result;
    } catch (e) {
      return { success: false, error: e.message };
    }
  },

  async injectTestProblem(problem) {
    try {
      const resp = await api.fetchApi("/api/cli/dispatch/test", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ problem: problem || "Test: Agent response latency exceeds 30s — possible LiteLLM timeout", severity: "high" }),
      });
      const result = await resp.json();
      await this.fetchDispatchStatus();
      return result;
    } catch (e) {
      return { success: false, error: e.message };
    }
  },

  // Dispatch Status & History
  async fetchDispatchStatus() {
    try {
      const resp = await api.fetchApi("/api/cli/dispatch/status");
      this.dispatchStatus = await resp.json();
    } catch (e) {
      this.dispatchStatus = { active_dispatches: 0, budget_ok: true, hourly_cost: 0, hourly_cost_limit: 1, total_dispatches: 0 };
    }
  },

  async fetchDispatchHistory() {
    try {
      const resp = await api.fetchApi("/api/cli/dispatch/history?limit=50");
      const data = await resp.json();
      this.dispatchHistory = data.history || [];
    } catch (e) {
      this.dispatchHistory = [];
    }
  },

  // Traffic
  async fetchTraffic() {
    try {
      const resp = await api.fetchApi("/api/cli/traffic");
      this.traffic = await resp.json();
    } catch (e) {
      this.traffic = { stats: {}, recent: [], anomalies: [] };
    }
  },

  // Config
  async fetchConfig() {
    try {
      const resp = await api.fetchApi("/api/cli/config");
      this.config = await resp.json();
    } catch (e) {
      this.config = {};
    }
  },

  async saveConfig(config) {
    try {
      const resp = await api.fetchApi("/api/cli/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      });
      const result = await resp.json();
      if (result.success) {
        await this.fetchConfig();
      }
      return result;
    } catch (e) {
      return { success: false, error: e.message };
    }
  },

  // Anti-Gaming
  async fetchAntiGaming() {
    try {
      const [statusResp, violationsResp, rulesResp, riskResp] = await Promise.all([
        api.fetchApi("/api/cli/anti-gaming/status"),
        api.fetchApi("/api/cli/anti-gaming/violations?limit=50"),
        api.fetchApi("/api/cli/anti-gaming/rules"),
        api.fetchApi("/api/cli/anti-gaming/risk-scores"),
      ]);
      this.antiGaming = await statusResp.json();
      const vData = await violationsResp.json();
      this.antiGamingViolations = vData.violations || [];
      const rData = await rulesResp.json();
      this.antiGamingRules = rData.rules || [];
      const rsData = await riskResp.json();
      this.antiGamingRiskScores = rsData.agents || [];
    } catch (e) {
      this.antiGaming = { enabled: false, error: e.message };
    }
  },

  async runAntiGamingScan() {
    this.antiGamingScanning = true;
    try {
      const resp = await api.fetchApi("/api/cli/anti-gaming/scan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
      const result = await resp.json();
      await this.fetchAntiGaming();
      return result;
    } catch (e) {
      return { success: false, error: e.message };
    } finally {
      this.antiGamingScanning = false;
    }
  },

  switchSection(section) {
    this.activeSection = section;
  },

  // Helpers
  formatTime(ts) {
    if (!ts) return "\u2014";
    const d = new Date(ts * 1000);
    return d.toLocaleString();
  },

  severityColor(severity) {
    const colors = {
      critical: "#e74c3c",
      high: "#e67e22",
      medium: "#f1c40f",
      low: "#2ecc71",
    };
    return colors[severity] || "#999";
  },
});

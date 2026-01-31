import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const model = {
  _initialized: false,
  _refreshTimer: null,

  // State
  tiers: [
    {
      id: "economy",
      name: "Economy",
      description: "Local models, zero cost. Best for simple tasks, docs, and boilerplate.",
      models: ["ollama/llama3", "ollama/codellama", "ollama/mistral"],
      costPer1k: 0,
      color: "#22c55e",
    },
    {
      id: "standard",
      name: "Standard",
      description: "Fast cloud models. Balanced speed and quality for everyday work.",
      models: ["gpt-4.1-mini", "gemini-2.5-flash", "claude-haiku"],
      costPer1k: 0.003,
      color: "#3b82f6",
    },
    {
      id: "priority",
      name: "Priority",
      description: "Strong cloud models. Maximum quality for complex reasoning and critical tasks.",
      models: ["claude-opus", "gpt-4.1", "gemini-2.5-pro"],
      costPer1k: 0.015,
      color: "#a855f7",
    },
  ],

  budget: {
    daily_spent: 0,
    daily_limit: 10,
    monthly_spent: 0,
    monthly_limit: 200,
  },

  autoTierRules: [
    { id: 1, complexity: "low", description: "Simple queries, formatting, boilerplate", tier: "economy", threshold: 50 },
    { id: 2, complexity: "medium", description: "Code generation, refactoring, analysis", tier: "standard", threshold: 150 },
    { id: 3, complexity: "high", description: "Architecture, security-critical, multi-step reasoning", tier: "priority", threshold: 300 },
    { id: 4, complexity: "critical", description: "Production deployments, incident response", tier: "priority", threshold: 0 },
  ],

  activeTab: "config",
  loading: false,
  error: null,

  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.refresh();
    this._refreshTimer = setInterval(() => this.refresh(), 30000);
  },

  destroy() {
    if (this._refreshTimer) {
      clearInterval(this._refreshTimer);
      this._refreshTimer = null;
    }
    this._initialized = false;
  },

  async refresh() {
    this.loading = true;
    this.error = null;

    try {
      const res = await fetchApi("/api/tiers/budget");
      if (res && res.ok) {
        const data = await res.json();
        if (data.daily_spent !== undefined) this.budget = data;
        if (data.tiers) this.tiers = data.tiers;
        if (data.rules) this.autoTierRules = data.rules;
      }
    } catch (e) {
      // Graceful failure -- keep defaults
      this.error = e.message;
    } finally {
      this.loading = false;
    }
  },

  setTab(tab) {
    this.activeTab = tab;
  },

  get budgetPercent() {
    if (!this.budget.daily_limit) return 0;
    return Math.min(100, Math.round((this.budget.daily_spent / this.budget.daily_limit) * 100));
  },

  get monthlyBudgetPercent() {
    if (!this.budget.monthly_limit) return 0;
    return Math.min(100, Math.round((this.budget.monthly_spent / this.budget.monthly_limit) * 100));
  },

  get isOverBudget() {
    return (
      this.budget.daily_spent >= this.budget.daily_limit ||
      this.budget.monthly_spent >= this.budget.monthly_limit
    );
  },

  get dailyBudgetLevel() {
    const pct = this.budgetPercent;
    if (pct < 75) return "ok";
    if (pct < 90) return "warn";
    return "danger";
  },

  get monthlyBudgetLevel() {
    const pct = this.monthlyBudgetPercent;
    if (pct < 75) return "ok";
    if (pct < 90) return "warn";
    return "danger";
  },
};

export const store = createStore("tiersStore", model);

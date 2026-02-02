import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const model = {
  _initialized: false,
  _refreshTimer: null,

  // Data
  plans: [],
  executions: [],
  workers: {},
  activeTab: "executions",
  loading: true,
  error: null,

  // New plan form
  newTask: "",
  newPriority: "medium",
  creatingPlan: false,
  executingPlan: false,

  // Selected items
  selectedPlan: null,
  selectedExecution: null,

  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.refresh();
    this._refreshTimer = setInterval(() => this.refresh(), 10000);

    // Listen for WebSocket updates
    if (window._io) {
      window._io.on("swarm_update", (data) => {
        if (data && data.id) {
          const idx = this.executions.findIndex(e => e.id === data.id);
          if (idx >= 0) {
            this.executions[idx] = data;
          } else {
            this.executions.unshift(data);
          }
        }
      });
    }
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
      const [plansRes, execRes, workersRes] = await Promise.all([
        fetchApi("/swarms/v1/plans"),
        fetchApi("/swarms/v1/executions"),
        fetchApi("/swarms/v1/workers"),
      ]);

      if (plansRes && plansRes.ok) this.plans = await plansRes.json();
      if (execRes && execRes.ok) this.executions = await execRes.json();
      if (workersRes && workersRes.ok) {
        const wd = await workersRes.json();
        this.workers = wd.workers || {};
      }
    } catch (e) {
      this.error = e.message;
    } finally {
      this.loading = false;
    }
  },

  setTab(tab) { this.activeTab = tab; },

  // Stats
  get activeCount() {
    return this.executions.filter(e => e.status === "executing").length;
  },
  get completedCount() {
    return this.executions.filter(e => e.status === "completed").length;
  },
  get failedCount() {
    return this.executions.filter(e => e.status === "failed").length;
  },
  get totalWorkers() {
    let count = 0;
    for (const [, w] of Object.entries(this.workers)) {
      if (w.available) count++;
    }
    return count;
  },

  // Plan creation
  async createPlan() {
    if (!this.newTask.trim()) return;
    this.creatingPlan = true;
    this.error = null;
    try {
      const res = await fetchApi("/swarms/v1/plans", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ task: this.newTask, priority: this.newPriority }),
      });
      if (!res || !res.ok) throw new Error("Failed to create plan");
      const plan = await res.json();
      this.plans.unshift(plan);
      this.selectedPlan = plan;
      this.newTask = "";
      this.activeTab = "plans";
    } catch (e) {
      this.error = e.message;
    } finally {
      this.creatingPlan = false;
    }
  },

  async executePlan(planId) {
    this.executingPlan = true;
    this.error = null;
    try {
      const res = await fetchApi(`/swarms/v1/plans/${planId}/execute`, { method: "POST" });
      if (!res || !res.ok) throw new Error("Failed to execute plan");
      const execution = await res.json();
      this.executions.unshift(execution);
      this.selectedExecution = execution;
      this.activeTab = "executions";
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    } finally {
      this.executingPlan = false;
    }
  },

  async cancelExecution(executionId) {
    try {
      await fetchApi(`/swarms/v1/executions/${executionId}/cancel`, { method: "POST" });
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async deletePlan(planId) {
    try {
      await fetchApi(`/swarms/v1/plans/${planId}`, { method: "DELETE" });
      this.plans = this.plans.filter(p => p.id !== planId);
      if (this.selectedPlan && this.selectedPlan.id === planId) this.selectedPlan = null;
    } catch (e) {
      this.error = e.message;
    }
  },

  selectExecution(ex) { this.selectedExecution = ex; },
  selectPlan(plan) { this.selectedPlan = plan; },

  stepStatusIcon(status) {
    return { completed: "check_circle", failed: "error", running: "play_circle", pending: "schedule", skipped: "block" }[status] || "help";
  },
  stepStatusColor(status) {
    return { completed: "var(--dp-text-success, #2ea043)", failed: "var(--dp-text-danger, #f85149)", running: "var(--dp-text-accent, #58a6ff)", pending: "var(--dp-text-muted, #8b949e)", skipped: "var(--dp-text-muted, #8b949e)" }[status] || "inherit";
  },
  workerBadgeColor(type) {
    return {
      claude: "#a855f7", ollama: "#22c55e", gemini: "#3b82f6", opencode: "#f97316",
      provider: "#ec4899",
      // Per-provider colors
      openai: "#10a37f", anthropic: "#d4a574", google: "#4285f4", groq: "#f55036",
      deepseek: "#0066ff", mistral: "#ff7000", cohere: "#39594d", xai: "#1da1f2",
      nvidia: "#76b900", together: "#6366f1", cerebras: "#ff4500", perplexity: "#20808d",
      meta: "#0668E1", microsoft: "#00a4ef", aws: "#ff9900", huggingface: "#ffd21e",
      openrouter: "#6366f1", sambanova: "#00c389", databricks: "#ff3621",
    }[type] || "#6b7280";
  },

  // Grouped view for workers tab
  get coreWorkers() {
    const core = ["claude", "ollama", "gemini", "opencode"];
    return Object.entries(this.workers).filter(([k]) => core.includes(k));
  },
  get providerWorkers() {
    const core = ["claude", "ollama", "gemini", "opencode"];
    return Object.entries(this.workers).filter(([k]) => !core.includes(k));
  },
  get configuredProviderCount() {
    return this.providerWorkers.filter(([, w]) => w.available || w.has_api_key).length;
  },
};

export const store = createStore("swarmsStore", model);

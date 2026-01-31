import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const model = {
  _initialized: false,
  _refreshTimer: null,

  // State
  agents: [],
  activeAgent: null,
  busStats: { totalMessages: 0, activeTopics: 0, avgThroughput: 0, recentMessages: [], topics: [] },
  routingRules: [],
  activeTab: "list",

  loading: true,
  error: null,

  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.refresh();
    this._refreshTimer = setInterval(() => this.refresh(), 15000);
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
      const results = await Promise.allSettled([
        this._fetch("/api/agents/list"),
        this._fetch("/api/agents/bus/stats"),
        this._fetch("/api/agents/routing/rules"),
      ]);

      if (results[0].status === "fulfilled") {
        this.agents = Array.isArray(results[0].value) ? results[0].value : (results[0].value.agents || []);
      }
      if (results[1].status === "fulfilled") {
        this.busStats = results[1].value || this.busStats;
      }
      if (results[2].status === "fulfilled") {
        this.routingRules = Array.isArray(results[2].value) ? results[2].value : (results[2].value.rules || []);
      }
    } catch (e) {
      this.error = e.message;
    } finally {
      this.loading = false;
    }
  },

  async _fetch(url) {
    const res = await fetchApi(url);
    if (!res || !res.ok) throw new Error(`${url} failed`);
    return res.json();
  },

  // Actions
  selectAgent(name) {
    this.activeAgent = this.agents.find(a => a.name === name) || null;
    if (this.activeAgent) this.activeTab = "detail";
  },

  setTab(tab) {
    this.activeTab = tab;
  },

  async startAgent(name) {
    try {
      await fetchApi("/api/agents/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name }),
      });
      await this.refresh();
    } catch (e) {
      this.error = `Failed to start agent: ${e.message}`;
    }
  },

  async stopAgent(name) {
    try {
      await fetchApi("/api/agents/stop", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name }),
      });
      await this.refresh();
    } catch (e) {
      this.error = `Failed to stop agent: ${e.message}`;
    }
  },

  async updateRule(rule) {
    try {
      await fetchApi("/api/agents/routing/rules", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(rule),
      });
      await this.refresh();
    } catch (e) {
      this.error = `Failed to update rule: ${e.message}`;
    }
  },

  // Computed
  get activeAgents() {
    return this.agents.filter(a => a.status === "running").length;
  },

  get agentTypes() {
    const groups = { builtin: [], custom: [], subagent: [] };
    for (const agent of this.agents) {
      const type = agent.type || "custom";
      if (groups[type]) {
        groups[type].push(agent);
      } else {
        groups.custom.push(agent);
      }
    }
    return groups;
  },
};

export const store = createStore("agentsStore", model);

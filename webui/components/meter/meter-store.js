import { createStore } from "/js/AlpineStore.js";

const API = globalThis.fetchApi || globalThis.fetch;
const POLL_INTERVAL = 30000; // 30 seconds

const meterStoreModel = {
  // State
  summary: {},
  timeseries: [],
  breakdown: [],
  budget: {},
  alertRules: [],
  activeAlerts: [],

  // Filters
  range: "24h",
  granularity: "hourly",
  groupBy: "provider",
  filterProvider: "",
  filterModel: "",

  // UI state
  loading: true,
  activeTab: "overview",
  error: null,
  _pollTimer: null,

  // Budget edit
  editingBudget: false,
  editDaily: 50,
  editMonthly: 500,

  // Alert rule edit
  editingAlert: false,
  editAlert: null,

  // Lifecycle
  onActivated() {
    this.refresh();
    this._pollTimer = setInterval(() => this.refresh(), POLL_INTERVAL);
  },

  onDeactivated() {
    if (this._pollTimer) {
      clearInterval(this._pollTimer);
      this._pollTimer = null;
    }
  },

  // Data fetching
  async refresh() {
    try {
      const [sumResp, budgetResp, alertsResp, activeResp] = await Promise.all([
        API(`/api/meter/summary?range=${this.range}`),
        API("/api/meter/budget"),
        API("/api/meter/alerts"),
        API("/api/meter/alerts/check"),
      ]);

      if (sumResp.ok) this.summary = await sumResp.json();
      if (budgetResp.ok) this.budget = await budgetResp.json();
      if (alertsResp.ok) {
        const d = await alertsResp.json();
        this.alertRules = d.alert_rules || [];
      }
      if (activeResp.ok) {
        const d = await activeResp.json();
        this.activeAlerts = d.triggered || [];
      }

      this.loading = false;
      this.error = null;
    } catch (e) {
      this.error = e.message || "Failed to fetch meter data";
      this.loading = false;
    }
  },

  async fetchTimeseries() {
    try {
      let url = `/api/meter/timeseries?range=${this.range}&granularity=${this.granularity}&group_by=${this.groupBy}`;
      if (this.filterProvider) url += `&provider=${encodeURIComponent(this.filterProvider)}`;
      if (this.filterModel) url += `&model=${encodeURIComponent(this.filterModel)}`;
      const resp = await API(url);
      if (resp.ok) {
        const d = await resp.json();
        this.timeseries = d.timeseries || [];
      }
    } catch (e) {
      console.warn("Failed to fetch timeseries:", e);
    }
  },

  async fetchBreakdown() {
    try {
      const resp = await API(`/api/meter/breakdown?range=${this.range}&dimension=${this.groupBy}`);
      if (resp.ok) {
        const d = await resp.json();
        this.breakdown = d.breakdown || [];
      }
    } catch (e) {
      console.warn("Failed to fetch breakdown:", e);
    }
  },

  // Budget
  startBudgetEdit() {
    this.editDaily = this.budget.daily_limit || 50;
    this.editMonthly = this.budget.monthly_limit || 500;
    this.editingBudget = true;
  },

  async saveBudget() {
    try {
      const resp = await API("/api/meter/budget", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          daily_limit: parseFloat(this.editDaily) || 50,
          monthly_limit: parseFloat(this.editMonthly) || 500,
        }),
      });
      if (resp.ok) {
        this.budget = await resp.json();
      }
    } catch (e) {
      console.warn("Failed to save budget:", e);
    }
    this.editingBudget = false;
  },

  // Alerts
  newAlertRule() {
    this.editAlert = {
      id: "",
      name: "",
      metric: "cost_usd",
      condition: ">=",
      threshold: 0,
      window: "daily",
      dimension: "",
      dimension_value: "",
      enabled: true,
      cooldown_minutes: 60,
    };
    this.editingAlert = true;
  },

  editAlertRule(rule) {
    this.editAlert = { ...rule };
    this.editingAlert = true;
  },

  async saveAlertRule() {
    if (!this.editAlert) return;
    try {
      const payload = { ...this.editAlert };
      if (!payload.dimension) {
        payload.dimension = null;
        payload.dimension_value = null;
      }
      payload.threshold = parseFloat(payload.threshold) || 0;
      payload.cooldown_minutes = parseInt(payload.cooldown_minutes) || 60;
      const resp = await API("/api/meter/alerts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (resp.ok) {
        await this.refresh();
      }
    } catch (e) {
      console.warn("Failed to save alert rule:", e);
    }
    this.editingAlert = false;
    this.editAlert = null;
  },

  async deleteAlertRule(id) {
    try {
      const resp = await API(`/api/meter/alerts/${id}`, { method: "DELETE" });
      if (resp.ok) {
        this.alertRules = this.alertRules.filter((r) => r.id !== id);
      }
    } catch (e) {
      console.warn("Failed to delete alert rule:", e);
    }
  },

  async toggleAlertRule(rule) {
    rule.enabled = !rule.enabled;
    try {
      await API("/api/meter/alerts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(rule),
      });
    } catch (e) {
      console.warn("Failed to toggle alert:", e);
      rule.enabled = !rule.enabled;
    }
  },

  // Export
  async exportCSV() {
    try {
      const resp = await API(`/api/meter/export?format=csv&range=${this.range}&group_by=${this.groupBy}`);
      if (resp.ok) {
        const csv = await resp.text();
        const blob = new Blob([csv], { type: "text/csv" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `meter_export_${this.range}.csv`;
        a.click();
        URL.revokeObjectURL(url);
      }
    } catch (e) {
      console.warn("Failed to export CSV:", e);
    }
  },

  // Filter change handlers
  async onRangeChange() {
    await Promise.all([this.refresh(), this.fetchTimeseries(), this.fetchBreakdown()]);
  },

  async onFilterChange() {
    await Promise.all([this.fetchTimeseries(), this.fetchBreakdown()]);
  },

  // Helpers
  formatCost(val) {
    if (val === undefined || val === null) return "$0.00";
    if (val < 0.01) return `$${val.toFixed(4)}`;
    return `$${val.toFixed(2)}`;
  },

  formatTokens(val) {
    if (!val) return "0";
    if (val >= 1000000) return `${(val / 1000000).toFixed(1)}M`;
    if (val >= 1000) return `${(val / 1000).toFixed(1)}K`;
    return val.toString();
  },

  getBudgetColor(pct) {
    if (pct >= 90) return "#ef4444";
    if (pct >= 80) return "#f97316";
    if (pct >= 60) return "#eab308";
    return "#22c55e";
  },

  getBudgetLabel(pct) {
    if (pct >= 90) return "Critical";
    if (pct >= 80) return "Warning";
    if (pct >= 60) return "Caution";
    return "OK";
  },

  get providers() {
    return Object.keys(this.summary.by_provider || {});
  },

  get models() {
    return Object.keys(this.summary.by_model || {});
  },

  get topProviders() {
    return this.breakdown.slice(0, 5);
  },
};

const store = createStore("meterStore", meterStoreModel);
export { store };

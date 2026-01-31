import { createStore } from "/js/AlpineStore.js";

const API = globalThis.fetchApi || globalThis.fetch;
const POLL_INTERVAL = 15000; // 15 seconds

const performanceStoreModel = {
  // State
  models: [],
  circuitBreakers: [],
  agentBus: {},
  agentRouter: {},
  routeCache: {},
  benchmarks: {},
  insights: {},
  selfReport: "",
  performanceSummary: {},
  performanceTrends: {},
  historicalComparison: {},
  entryCount: 0,
  recentResponses: [],
  loading: true,
  lastRefresh: null,
  error: null,
  _pollTimer: null,

  // Lifecycle
  onTabActivated() {
    this.refresh();
    this._pollTimer = setInterval(() => this.refresh(), POLL_INTERVAL);
  },

  onModalClosed() {
    if (this._pollTimer) {
      clearInterval(this._pollTimer);
      this._pollTimer = null;
    }
  },

  // Data fetching
  async refresh() {
    try {
      const response = await API("/metrics_dashboard", {
        method: "GET",
        headers: { "Content-Type": "application/json" },
      });
      if (!response.ok) {
        this.error = `HTTP ${response.status}`;
        return;
      }
      const data = await response.json();

      this.models = data.models || [];
      this.circuitBreakers = data.circuit_breakers || [];
      this.agentBus = data.agent_bus || {};
      this.agentRouter = data.agent_router || {};
      this.routeCache = data.route_cache || {};
      this.benchmarks = data.benchmarks || {};
      this.insights = data.insights || {};
      this.selfReport = data.self_report || "";
      this.performanceSummary = data.performance_summary || {};
      this.performanceTrends = data.performance_trends || {};
      this.entryCount = data.performance_entry_count || 0;
      this.loading = false;
      this.error = null;
      this.lastRefresh = new Date().toLocaleTimeString();

      // Fetch historical comparison data
      try {
        const histResp = await API("/api/performance/history", {
          method: "GET",
          headers: { "Content-Type": "application/json" },
        });
        if (histResp.ok) {
          this.historicalComparison = await histResp.json();
        }
      } catch (_) {
        // Historical data is optional — don't fail the refresh
      }
    } catch (e) {
      this.error = e.message || "Failed to fetch metrics";
      this.loading = false;
    }
  },

  // Socket.io per-response metrics
  addResponseMetric(metric) {
    this.recentResponses.push({
      ...metric,
      _time: new Date().toLocaleTimeString(),
    });
    if (this.recentResponses.length > 20) {
      this.recentResponses.shift();
    }
  },

  // Feedback submission
  async submitFeedback(msgId, score) {
    if (!msgId && msgId !== 0) return;
    try {
      await API("/api/performance/feedback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ msg_id: msgId, score: score }),
      });
    } catch (e) {
      console.warn("Failed to submit feedback:", e);
    }
  },

  // Helpers
  getBenchmark(modelName) {
    if (!modelName || !this.benchmarks) return null;
    // Exact match
    if (this.benchmarks[modelName]) return this.benchmarks[modelName];
    // Fuzzy: check if any benchmark key is contained in modelName
    for (const key of Object.keys(this.benchmarks)) {
      if (modelName.includes(key) || key.includes(modelName)) {
        return this.benchmarks[key];
      }
    }
    return null;
  },

  getCircuitStateClass(state) {
    if (state === "closed") return "cb-closed";
    if (state === "open") return "cb-open";
    if (state === "half_open") return "cb-half-open";
    return "";
  },

  formatLatency(ms) {
    if (!ms || ms === 0) return "-";
    return ms < 1000 ? `${Math.round(ms)}ms` : `${(ms / 1000).toFixed(1)}s`;
  },

  formatPercent(rate) {
    if (rate === undefined || rate === null) return "-";
    return `${(rate * 100).toFixed(1)}%`;
  },

  formatCost(cost) {
    if (!cost) return "$0.00";
    return `$${cost.toFixed(4)}`;
  },

  get healthyProviders() {
    if (!this.circuitBreakers.length) return "0/0";
    const healthy = this.circuitBreakers.filter(
      (cb) => cb.state === "closed"
    ).length;
    return `${healthy}/${this.circuitBreakers.length}`;
  },

  get totalRequests() {
    return this.performanceSummary.total_calls || 0;
  },

  get successRate() {
    return this.formatPercent(this.performanceSummary.success_rate);
  },

  get hasAlerts() {
    return (this.insights.alerts || []).length > 0;
  },

  get latencyBarMax() {
    if (!this.recentResponses.length) return 1000;
    return Math.max(
      ...this.recentResponses.map((r) => r.avg_latency_ms || 0),
      500
    );
  },
};

const store = createStore("modelPerformance", performanceStoreModel);
export { store };

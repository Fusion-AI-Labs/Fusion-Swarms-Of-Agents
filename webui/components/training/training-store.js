import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const model = {
  _initialized: false,
  _refreshTimer: null,

  runs: [],
  datasets: [],
  activeTab: "runs",
  selectedRun: null,
  loading: true,
  error: null,

  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.refresh();
    this._refreshTimer = setInterval(() => this.refresh(), 10000);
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
        this._fetch("/api/training/runs"),
        this._fetch("/api/training/datasets"),
      ]);

      if (results[0].status === "fulfilled") {
        const data = results[0].value;
        this.runs = Array.isArray(data) ? data : (data.runs || []);
      }
      if (results[1].status === "fulfilled") {
        const data = results[1].value;
        this.datasets = Array.isArray(data) ? data : (data.datasets || []);
      }
    } catch (e) {
      this.error = e.message;
    } finally {
      this.loading = false;
    }
  },

  async _fetch(url) {
    const res = await fetchApi(url);
    if (!res || !res.ok) throw new Error(url + " failed");
    return res.json();
  },

  setTab(tab) {
    this.activeTab = tab;
  },

  selectRun(run) {
    this.selectedRun = run;
  },

  async startRun(config) {
    try {
      const res = await fetchApi("/api/training/runs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      });
      if (!res || !res.ok) throw new Error("Failed to start training run");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async stopRun(id) {
    try {
      const res = await fetchApi("/api/training/runs/" + id + "/stop", { method: "POST" });
      if (!res || !res.ok) throw new Error("Failed to stop training run");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  get activeRuns() {
    return this.runs.filter(r => r.status === "running");
  },

  get completedRuns() {
    return this.runs.filter(r => r.status === "completed" || r.status === "failed" || r.status === "stopped");
  },

  get activeRunCount() {
    return this.activeRuns.length;
  },

  epochProgress(run) {
    if (!run.totalEpochs || run.totalEpochs === 0) return 0;
    return Math.min(100, Math.round((run.epoch / run.totalEpochs) * 100));
  },

  formatLoss(val) {
    if (val === null || val === undefined) return "-";
    return parseFloat(val).toFixed(4);
  },

  formatAccuracy(val) {
    if (val === null || val === undefined) return "-";
    return (parseFloat(val) * 100).toFixed(1) + "%";
  },
};

export const store = createStore("trainingStore", model);

import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const model = {
  _initialized: false,
  _refreshTimer: null,

  suites: [],
  results: [],
  activeTab: "suites",
  selectedSuite: null,
  loading: true,
  error: null,

  // Phase 10G additions
  graderConfig: { type: "exact_match", llmModel: "", customRegex: "", customScript: "" },
  abTests: [],
  datasets: [],
  availableModels: [],
  benchmarkRuns: [],
  alerts: { rules: [], triggered: [] },
  trendData: [],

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
      const results = await Promise.allSettled([
        this._fetch("/api/eval/suites"),
        this._fetch("/api/eval/results"),
        this._fetch("/api/eval/grader"),
        this._fetch("/api/eval/ab-tests"),
        this._fetch("/api/eval/datasets"),
        this._fetch("/api/eval/models"),
        this._fetch("/api/eval/benchmarks"),
        this._fetch("/api/eval/alerts"),
        this._fetch("/api/eval/trends"),
      ]);

      if (results[0].status === "fulfilled") {
        const data = results[0].value;
        this.suites = Array.isArray(data) ? data : (data.suites || []);
      }
      if (results[1].status === "fulfilled") {
        const data = results[1].value;
        this.results = Array.isArray(data) ? data : (data.results || []);
      }
      if (results[2].status === "fulfilled") {
        this.graderConfig = results[2].value || this.graderConfig;
      }
      if (results[3].status === "fulfilled") {
        const data = results[3].value;
        this.abTests = Array.isArray(data) ? data : (data.tests || []);
      }
      if (results[4].status === "fulfilled") {
        const data = results[4].value;
        this.datasets = Array.isArray(data) ? data : (data.datasets || []);
      }
      if (results[5].status === "fulfilled") {
        const data = results[5].value;
        this.availableModels = Array.isArray(data) ? data : (data.models || []);
      }
      if (results[6].status === "fulfilled") {
        const data = results[6].value;
        this.benchmarkRuns = Array.isArray(data) ? data : (data.runs || []);
      }
      if (results[7].status === "fulfilled") {
        const data = results[7].value;
        this.alerts = data || this.alerts;
      }
      if (results[8].status === "fulfilled") {
        const data = results[8].value;
        this.trendData = Array.isArray(data) ? data : (data.points || []);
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

  selectSuite(suite) {
    this.selectedSuite = suite;
    if (suite) this.activeTab = "results";
  },

  async runSuite(id) {
    try {
      const res = await fetchApi("/api/eval/suites/" + id + "/run", { method: "POST" });
      if (!res || !res.ok) throw new Error("Failed to run suite");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  get suiteCount() {
    return this.suites.length;
  },

  get totalTests() {
    return this.results.length;
  },

  get passCount() {
    return this.results.filter(r => r.status === "pass").length;
  },

  get failCount() {
    return this.results.filter(r => r.status === "fail").length;
  },

  get skipCount() {
    return this.results.filter(r => r.status === "skip").length;
  },

  get passRate() {
    const total = this.passCount + this.failCount;
    if (total === 0) return 0;
    return Math.round((this.passCount / total) * 100);
  },

  get avgDuration() {
    if (this.results.length === 0) return 0;
    const sum = this.results.reduce((acc, r) => acc + (r.duration || 0), 0);
    return Math.round(sum / this.results.length);
  },

  filteredResults() {
    if (!this.selectedSuite) return this.results;
    return this.results.filter(r => r.suiteId === this.selectedSuite.id);
  },

  suitePassRate(suite) {
    const sr = this.results.filter(r => r.suiteId === suite.id);
    const passed = sr.filter(r => r.status === "pass").length;
    const total = sr.filter(r => r.status === "pass" || r.status === "fail").length;
    if (total === 0) return 0;
    return Math.round((passed / total) * 100);
  },

  // --- Grader Config ---
  async saveGraderConfig(config) {
    try {
      const res = await fetchApi("/api/eval/grader", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      });
      if (!res || !res.ok) throw new Error("Failed to save grader config");
      this.graderConfig = config;
    } catch (e) {
      this.error = e.message;
    }
  },

  // --- A/B Tests ---
  async startAbTest(config) {
    try {
      const res = await fetchApi("/api/eval/ab-tests", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      });
      if (!res || !res.ok) throw new Error("Failed to start A/B test");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  // --- Datasets ---
  async createDataset(dataset) {
    try {
      const res = await fetchApi("/api/eval/datasets", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(dataset),
      });
      if (!res || !res.ok) throw new Error("Failed to create dataset");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async uploadDataset(datasetId) {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = ".jsonl";
    input.onchange = async () => {
      if (!input.files[0]) return;
      const formData = new FormData();
      formData.append("file", input.files[0]);
      try {
        const res = await fetchApi("/api/eval/datasets/" + datasetId + "/upload", {
          method: "POST",
          body: formData,
        });
        if (!res || !res.ok) throw new Error("Failed to upload dataset");
        await this.refresh();
      } catch (e) {
        this.error = e.message;
      }
    };
    input.click();
  },

  async saveDatasetEntry(datasetId, entry) {
    try {
      const url = entry.id
        ? "/api/eval/datasets/" + datasetId + "/entries/" + entry.id
        : "/api/eval/datasets/" + datasetId + "/entries";
      const res = await fetchApi(url, {
        method: entry.id ? "PUT" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(entry),
      });
      if (!res || !res.ok) throw new Error("Failed to save entry");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async deleteDatasetEntry(datasetId, entryId) {
    try {
      const res = await fetchApi("/api/eval/datasets/" + datasetId + "/entries/" + entryId, {
        method: "DELETE",
      });
      if (!res || !res.ok) throw new Error("Failed to delete entry");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  // --- Benchmarks ---
  async runBenchmark(config) {
    try {
      const res = await fetchApi("/api/eval/benchmarks/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      });
      if (!res || !res.ok) throw new Error("Failed to run benchmark");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  // --- Alerts ---
  async addAlert(rule) {
    try {
      const res = await fetchApi("/api/eval/alerts/rules", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(rule),
      });
      if (!res || !res.ok) throw new Error("Failed to add alert rule");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async deleteAlertRule(id) {
    try {
      const res = await fetchApi("/api/eval/alerts/rules/" + id, { method: "DELETE" });
      if (!res || !res.ok) throw new Error("Failed to delete alert rule");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async acknowledgeAlert(id) {
    try {
      const res = await fetchApi("/api/eval/alerts/" + id + "/acknowledge", { method: "POST" });
      if (!res || !res.ok) throw new Error("Failed to acknowledge alert");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },
};

export const store = createStore("evalStore", model);

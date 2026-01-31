import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const model = {
  _initialized: false,
  _refreshTimer: null,

  jobs: [],
  activeTab: "queue",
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
      const res = await fetchApi("/api/batch/jobs");
      if (!res || !res.ok) throw new Error("Failed to fetch batch jobs");
      const data = await res.json();
      this.jobs = Array.isArray(data) ? data : (data.jobs || []);
    } catch (e) {
      this.error = e.message;
    } finally {
      this.loading = false;
    }
  },

  setTab(tab) {
    this.activeTab = tab;
  },

  async submitJob(job) {
    try {
      const res = await fetchApi("/api/batch/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(job),
      });
      if (!res || !res.ok) throw new Error("Failed to submit job");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async cancelJob(id) {
    try {
      const res = await fetchApi("/api/batch/jobs/" + id + "/cancel", { method: "POST" });
      if (!res || !res.ok) throw new Error("Failed to cancel job");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async saveConfig(config) {
    this.error = null;
    try {
      const res = await fetchApi("/api/batch/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      });
      if (!res || !res.ok) throw new Error("Failed to save batch config");
    } catch (e) {
      this.error = e.message;
      throw e;
    }
  },

  get activeJobs() {
    return this.jobs.filter(j => j.status === "running" || j.status === "queued");
  },

  get completedJobs() {
    return this.jobs.filter(j => j.status === "completed" || j.status === "failed" || j.status === "cancelled");
  },

  get activeCount() {
    return this.jobs.filter(j => j.status === "running").length;
  },

  get queuedCount() {
    return this.jobs.filter(j => j.status === "queued").length;
  },

  get completedCount() {
    return this.completedJobs.length;
  },

  jobProgress(job) {
    if (!job.total || job.total === 0) return 0;
    return Math.min(100, Math.round((job.progress / job.total) * 100));
  },

  jobDuration(job) {
    if (!job.startedAt) return "-";
    const start = new Date(job.startedAt);
    const end = job.completedAt ? new Date(job.completedAt) : new Date();
    const secs = Math.round((end - start) / 1000);
    if (secs < 60) return secs + "s";
    if (secs < 3600) return Math.floor(secs / 60) + "m " + (secs % 60) + "s";
    return Math.floor(secs / 3600) + "h " + Math.floor((secs % 3600) / 60) + "m";
  },
};

export const store = createStore("batchStore", model);

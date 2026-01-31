import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const model = {
  _initialized: false,
  _refreshTimer: null,

  workflows: [],
  activeTab: "list",
  selectedWorkflow: null,
  loading: true,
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
      const res = await fetchApi("/api/workflows");
      if (!res || !res.ok) throw new Error("Failed to fetch workflows");
      const data = await res.json();
      this.workflows = Array.isArray(data) ? data : (data.workflows || []);
    } catch (e) {
      this.error = e.message;
    } finally {
      this.loading = false;
    }
  },

  setTab(tab) {
    this.activeTab = tab;
  },

  selectWorkflow(wf) {
    this.selectedWorkflow = wf ? JSON.parse(JSON.stringify(wf)) : {
      id: null,
      name: "",
      description: "",
      steps: [],
      status: "idle",
      lastRun: null,
      runCount: 0,
    };
    this.activeTab = "editor";
  },

  async runWorkflow(id) {
    try {
      const res = await fetchApi("/api/workflows/" + id + "/run", { method: "POST" });
      if (!res || !res.ok) throw new Error("Failed to run workflow");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async deleteWorkflow(id) {
    try {
      const res = await fetchApi("/api/workflows/" + id, { method: "DELETE" });
      if (!res || !res.ok) throw new Error("Failed to delete workflow");
      this.workflows = this.workflows.filter(w => w.id !== id);
    } catch (e) {
      this.error = e.message;
    }
  },

  async saveWorkflow() {
    if (!this.selectedWorkflow) return;
    try {
      const method = this.selectedWorkflow.id ? "PUT" : "POST";
      const url = this.selectedWorkflow.id
        ? "/api/workflows/" + this.selectedWorkflow.id
        : "/api/workflows";
      const res = await fetchApi(url, {
        method,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(this.selectedWorkflow),
      });
      if (!res || !res.ok) throw new Error("Failed to save workflow");
      await this.refresh();
      this.activeTab = "list";
    } catch (e) {
      this.error = e.message;
    }
  },

  addStep() {
    if (!this.selectedWorkflow) return;
    this.selectedWorkflow.steps.push({
      type: "tool_call",
      name: "",
      config: {},
    });
  },

  removeStep(index) {
    if (!this.selectedWorkflow) return;
    this.selectedWorkflow.steps.splice(index, 1);
  },

  get workflowCount() {
    return this.workflows.length;
  },

  get runningCount() {
    return this.workflows.filter(w => w.status === "running").length;
  },

  get completedCount() {
    return this.workflows.filter(w => w.status === "completed").length;
  },

  get runHistory() {
    return this.workflows
      .filter(w => w.lastRun)
      .sort((a, b) => new Date(b.lastRun) - new Date(a.lastRun));
  },
};

export const store = createStore("workflowsStore", model);

import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const model = {
  _initialized: false,
  _refreshTimer: null,

  workflows: [],
  executions: [],
  templates: [],
  queueStatus: { size: 0, running: false, items: [] },
  triggers: [],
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
      const results = await Promise.allSettled([
        this._fetchJson("/api/workflows"),
        this._fetchJson("/api/workflows/executions"),
        this._fetchJson("/api/workflows/templates"),
        this._fetchJson("/api/workflows/queue/status"),
        this._fetchJson("/api/workflows/triggers"),
      ]);

      if (results[0].status === "fulfilled") {
        const data = results[0].value;
        this.workflows = Array.isArray(data) ? data : (data.workflows || []);
      }
      if (results[1].status === "fulfilled") {
        this.executions = results[1].value.executions || [];
      }
      if (results[2].status === "fulfilled") {
        this.templates = results[2].value.templates || [];
      }
      if (results[3].status === "fulfilled") {
        this.queueStatus = results[3].value;
      }
      if (results[4].status === "fulfilled") {
        const data = results[4].value;
        this.triggers = data.triggers || (Array.isArray(data) ? data : []);
      }
    } catch (e) {
      this.error = e.message;
    } finally {
      this.loading = false;
    }
  },

  async _fetchJson(url) {
    const res = await fetchApi(url);
    if (!res || !res.ok) throw new Error(url + " failed");
    return res.json();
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
      const res = await fetchApi("/api/workflows/" + id + "/execute", { method: "POST" });
      if (!res || !res.ok) throw new Error("Failed to execute workflow");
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

  async enqueueWorkflow(workflowId, context, priority) {
    try {
      const res = await fetchApi("/api/workflows/queue", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ workflow_id: workflowId, context: context || {}, priority: priority || 0 }),
      });
      if (!res || !res.ok) throw new Error("Failed to enqueue workflow");
      await this.refresh();
      return await res.json();
    } catch (e) {
      this.error = e.message;
      return null;
    }
  },

  async createFromTemplate(templateName) {
    try {
      const res = await fetchApi("/api/workflows/templates/" + templateName + "/create", {
        method: "POST",
      });
      if (!res || !res.ok) throw new Error("Failed to create from template");
      await this.refresh();
      return await res.json();
    } catch (e) {
      this.error = e.message;
      return null;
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

  get queueSize() {
    return this.queueStatus.size || 0;
  },

  get templateCount() {
    return this.templates.length;
  },

  get runHistory() {
    return this.workflows
      .filter(w => w.lastRun)
      .sort((a, b) => new Date(b.lastRun) - new Date(a.lastRun));
  },
};

export const store = createStore("workflowsStore", model);

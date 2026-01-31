import { createStore } from "/js/AlpineStore.js";

const _fetch = globalThis.fetchApi || globalThis.fetch;

const model = {
  _initialized: false,
  _refreshTimer: null,

  branches: [],
  activeBranch: null,
  compaction: {
    currentTokens: 0,
    maxTokens: 128000,
    threshold: 0.85,
    autoCompact: true,
    history: [],
  },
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
      const res = await _fetch("/api/chat/branches");
      if (!res || !res.ok) throw new Error("Failed to fetch branches");
      const data = await res.json();
      this.branches = Array.isArray(data) ? data : (data.branches || []);
      if (data.activeBranch !== undefined) this.activeBranch = data.activeBranch;
      if (data.compaction) {
        Object.assign(this.compaction, data.compaction);
      }
    } catch (e) {
      this.error = e.message;
    } finally {
      this.loading = false;
    }
  },

  async selectBranch(id) {
    try {
      const res = await _fetch("/api/chat/branches/" + id + "/select", { method: "POST" });
      if (!res || !res.ok) throw new Error("Failed to select branch");
      this.activeBranch = id;
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async createBranch(parentId) {
    try {
      const res = await _fetch("/api/chat/branches", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ parentId }),
      });
      if (!res || !res.ok) throw new Error("Failed to create branch");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async deleteBranch(id) {
    try {
      const res = await _fetch("/api/chat/branches/" + id, { method: "DELETE" });
      if (!res || !res.ok) throw new Error("Failed to delete branch");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async getCompactionInfo() {
    try {
      const res = await _fetch("/api/chat/compaction");
      if (!res || !res.ok) throw new Error("Failed to fetch compaction info");
      const data = await res.json();
      Object.assign(this.compaction, data);
    } catch (e) {
      this.error = e.message;
    }
  },

  async compactNow() {
    try {
      const res = await _fetch("/api/chat/compaction/run", { method: "POST" });
      if (!res || !res.ok) throw new Error("Failed to compact");
      await this.getCompactionInfo();
    } catch (e) {
      this.error = e.message;
    }
  },

  async setAutoCompact(enabled) {
    this.compaction.autoCompact = enabled;
    try {
      await _fetch("/api/chat/compaction/config", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ autoCompact: enabled, threshold: this.compaction.threshold }),
      });
    } catch (e) {
      this.error = e.message;
    }
  },

  async setThreshold(val) {
    this.compaction.threshold = val;
    try {
      await _fetch("/api/chat/compaction/config", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ autoCompact: this.compaction.autoCompact, threshold: val }),
      });
    } catch (e) {
      this.error = e.message;
    }
  },

  async importConversation(file, format) {
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("format", format);
      const res = await _fetch("/api/chat/import", { method: "POST", body: formData });
      if (!res || !res.ok) throw new Error("Failed to import conversation");
      await this.refresh();
      return await res.json();
    } catch (e) {
      this.error = e.message;
      return null;
    }
  },

  get branchTree() {
    const map = {};
    const roots = [];
    this.branches.forEach(b => { map[b.id] = { ...b, children: [] }; });
    this.branches.forEach(b => {
      if (b.parentId && map[b.parentId]) {
        map[b.parentId].children.push(map[b.id]);
      } else {
        roots.push(map[b.id]);
      }
    });
    return roots;
  },

  get branchCount() {
    return this.branches.length;
  },
};

export const store = createStore("branchStore", model);

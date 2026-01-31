import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const model = {
  _initialized: false,
  _refreshTimer: null,

  permissions: [],
  auditLog: [],
  rateLimits: {},
  moderationConfig: {
    nsfw: false,
    pii: false,
    injection: false,
    blockedPatterns: [],
    sensitivity: 50,
  },
  activeTab: "permissions",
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
        this._fetch("/api/security/status"),
        this._fetch("/api/security/audit"),
        this._fetch("/api/security/rate-limits"),
        this._fetch("/api/security/moderation"),
      ]);

      if (results[0].status === "fulfilled") {
        const data = results[0].value;
        this.permissions = data.permissions || [];
      }
      if (results[1].status === "fulfilled") {
        const data = results[1].value;
        this.auditLog = data.entries || [];
      }
      if (results[2].status === "fulfilled") {
        this.rateLimits = results[2].value || {};
      }
      if (results[3].status === "fulfilled") {
        const data = results[3].value;
        if (data) this.moderationConfig = { ...this.moderationConfig, ...data };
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

  setTab(tab) {
    this.activeTab = tab;
  },

  async updatePermission(id, level) {
    try {
      const res = await fetchApi("/api/security/permissions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id, level }),
      });
      if (!res || !res.ok) throw new Error("Update failed");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async updateRateLimit(endpoint, rpm, rph) {
    try {
      const res = await fetchApi("/api/security/rate-limits", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ endpoint, rpm, rph }),
      });
      if (!res || !res.ok) throw new Error("Update rate limit failed");
    } catch (e) {
      this.error = e.message;
    }
  },

  async clearAudit() {
    try {
      const res = await fetchApi("/api/security/audit/clear", {
        method: "POST",
      });
      if (!res || !res.ok) throw new Error("Clear failed");
      this.auditLog = [];
    } catch (e) {
      this.error = e.message;
    }
  },

  get permissionCount() {
    return this.permissions.length;
  },

  get auditCount() {
    return this.auditLog.length;
  },
};

export const store = createStore("securityStore", model);

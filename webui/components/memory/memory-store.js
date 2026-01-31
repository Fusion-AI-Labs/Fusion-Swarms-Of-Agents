import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const model = {
  _initialized: false,
  _refreshTimer: null,

  memories: [],
  areas: ["main", "fragments", "solutions", "metadata"],
  stats: { total: 0, byArea: {} },
  activeTab: "browse",
  selectedArea: "main",
  searchQuery: "",
  searchResults: [],
  recentInsertions: [],
  loading: true,
  error: null,

  // Pagination
  page: 0,
  pageSize: 25,
  hasMore: false,

  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.refresh();
    this._refreshTimer = setInterval(() => this.refresh(), 60000);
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
        this._fetch("/api/memory/stats"),
        this._fetch("/api/memory/list?area=" + encodeURIComponent(this.selectedArea) + "&page=" + this.page + "&size=" + this.pageSize),
        this._fetch("/api/memory/recent"),
      ]);

      if (results[0].status === "fulfilled") {
        const data = results[0].value;
        this.stats = {
          total: data.total || 0,
          byArea: data.byArea || data.by_area || {},
        };
      }
      if (results[1].status === "fulfilled") {
        const data = results[1].value;
        this.memories = data.memories || data.items || [];
        this.hasMore = data.hasMore || false;
      }
      if (results[2].status === "fulfilled") {
        const data = results[2].value;
        this.recentInsertions = data.recent || [];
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

  setArea(area) {
    this.selectedArea = area;
    this.page = 0;
    this.refresh();
  },

  loadMore() {
    this.page++;
    this.refresh();
  },

  async search() {
    if (!this.searchQuery.trim()) {
      this.searchResults = [];
      return;
    }
    this.loading = true;
    try {
      const res = await fetchApi("/api/memory/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: this.searchQuery }),
      });
      if (!res || !res.ok) throw new Error("Search failed");
      const data = await res.json();
      this.searchResults = data.results || [];
    } catch (e) {
      this.error = e.message;
    } finally {
      this.loading = false;
    }
  },

  async deleteMemory(memoryId) {
    try {
      const res = await fetchApi("/api/memory/" + encodeURIComponent(memoryId), {
        method: "DELETE",
      });
      if (!res || !res.ok) throw new Error("Delete failed");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async insertMemory(content, area) {
    try {
      const res = await fetchApi("/api/memory/insert", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content, area: area || this.selectedArea }),
      });
      if (!res || !res.ok) throw new Error("Insert failed");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  get totalMemories() {
    return this.stats.total;
  },
};

export const store = createStore("memoryStore", model);

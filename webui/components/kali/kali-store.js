import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const CATEGORY_ICONS = {
  "information-gathering": "search",
  "vulnerability-analysis": "bug_report",
  "web-application-analysis": "language",
  "database-assessment": "storage",
  "password-attacks": "lock_open",
  "wireless-attacks": "wifi",
  "reverse-engineering": "settings_backup_restore",
  "exploitation-tools": "pest_control",
  "sniffing-spoofing": "wifi_tethering",
  "post-exploitation": "admin_panel_settings",
  "forensics": "fingerprint",
  "reporting-tools": "summarize",
  "social-engineering-tools": "people",
  "system-services": "dns",
};

const CATEGORY_COLORS = {
  "information-gathering": "#5D8BF4",
  "vulnerability-analysis": "#ef4444",
  "web-application-analysis": "#3B82F6",
  "database-assessment": "#8B5CF6",
  "password-attacks": "#F59E0B",
  "wireless-attacks": "#06B6D4",
  "reverse-engineering": "#10B981",
  "exploitation-tools": "#ef4444",
  "sniffing-spoofing": "#F97316",
  "post-exploitation": "#DC2626",
  "forensics": "#2563EB",
  "reporting-tools": "#6B7280",
  "social-engineering-tools": "#EC4899",
  "system-services": "#6366F1",
};

const model = {
  _initialized: false,
  _refreshTimer: null,

  // State
  status: { os: "", apt: false, repo_configured: false, installed_count: 0 },
  categories: [],
  tools: [],
  installedTools: [],
  selectedCategory: null,
  selectedTool: null,
  searchQuery: "",
  searchResults: [],
  suggestions: [],
  taskDescription: "",
  activeTab: "categories",

  // Tool execution
  runOutput: null,
  runError: null,
  isRunning: false,
  runArgs: "",

  // Install
  installProgress: null,
  isInstalling: false,

  // Repo update
  isUpdating: false,

  loading: true,
  error: null,

  // Category metadata
  CATEGORY_ICONS,
  CATEGORY_COLORS,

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
        this._fetchJson("/api/kali/status"),
        this._fetchJson("/api/kali/categories"),
        this._fetchJson("/api/kali/installed"),
      ]);

      if (results[0].status === "fulfilled") {
        this.status = results[0].value;
      }
      if (results[1].status === "fulfilled") {
        const data = results[1].value;
        this.categories = Array.isArray(data) ? data : (data.categories || []);
      }
      if (results[2].status === "fulfilled") {
        const data = results[2].value;
        this.installedTools = Array.isArray(data) ? data : (data.installed || data.tools || []);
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

  // Navigation
  setTab(tab) {
    this.activeTab = tab;
    this.selectedTool = null;
    if (tab === "tools" && this.tools.length === 0 && !this.selectedCategory) {
      this.searchTools();
    }
  },

  // Categories
  async selectCategory(cat) {
    this.selectedCategory = cat;
    this.loading = true;
    this.error = null;

    try {
      const data = await this._fetchJson("/api/kali/categories/" + encodeURIComponent(cat));
      this.tools = Array.isArray(data) ? data : (data.tools || []);
      this.activeTab = "tools";
    } catch (e) {
      this.error = "Failed to load tools for " + cat + ": " + e.message;
      this.tools = [];
    } finally {
      this.loading = false;
    }
  },

  // Search
  async searchTools() {
    if (!this.searchQuery && !this.selectedCategory) {
      this.searchResults = [];
      return;
    }

    this.loading = true;
    this.error = null;

    try {
      const params = new URLSearchParams();
      if (this.searchQuery) params.set("q", this.searchQuery);
      if (this.selectedCategory) params.set("category", this.selectedCategory);
      const data = await this._fetchJson("/api/kali/tools?" + params.toString());
      this.searchResults = Array.isArray(data) ? data : (data.tools || []);
    } catch (e) {
      this.error = "Search failed: " + e.message;
      this.searchResults = [];
    } finally {
      this.loading = false;
    }
  },

  // Tool details
  async selectTool(name) {
    this.loading = true;
    this.error = null;
    this.runOutput = null;
    this.runError = null;
    this.runArgs = "";

    try {
      const data = await this._fetchJson("/api/kali/tools/" + encodeURIComponent(name));
      this.selectedTool = data;
    } catch (e) {
      this.error = "Failed to load tool details: " + e.message;
      this.selectedTool = null;
    } finally {
      this.loading = false;
    }
  },

  closeToolDetail() {
    this.selectedTool = null;
    this.runOutput = null;
    this.runError = null;
    this.runArgs = "";
  },

  // Install
  async installTool(name) {
    this.isInstalling = true;
    this.installProgress = "Installing " + name + "...";
    this.error = null;

    try {
      const res = await fetchApi("/api/kali/install", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tool: name }),
      });
      if (!res || !res.ok) throw new Error("Install request failed");
      const data = await res.json();
      this.installProgress = data.message || ("Successfully installed " + name);
      await this.refresh();
      // Re-fetch tool detail if we still have it selected
      if (this.selectedTool && this.selectedTool.name === name) {
        await this.selectTool(name);
      }
    } catch (e) {
      this.error = "Failed to install " + name + ": " + e.message;
      this.installProgress = null;
    } finally {
      this.isInstalling = false;
    }
  },

  // Run
  async runTool(name, args) {
    this.isRunning = true;
    this.runOutput = null;
    this.runError = null;

    try {
      const res = await fetchApi("/api/kali/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tool: name, args: args || "" }),
      });
      if (!res || !res.ok) throw new Error("Run request failed");
      const data = await res.json();
      this.runOutput = data.output || data.stdout || "";
      if (data.stderr) this.runError = data.stderr;
    } catch (e) {
      this.runError = "Failed to run " + name + ": " + e.message;
    } finally {
      this.isRunning = false;
    }
  },

  // Suggest
  async suggestTools() {
    if (!this.taskDescription.trim()) return;

    this.loading = true;
    this.error = null;
    this.suggestions = [];

    try {
      const params = new URLSearchParams({ task: this.taskDescription });
      const data = await this._fetchJson("/api/kali/suggest?" + params.toString());
      this.suggestions = Array.isArray(data) ? data : (data.suggestions || data.tools || []);
    } catch (e) {
      this.error = "Suggestion failed: " + e.message;
      this.suggestions = [];
    } finally {
      this.loading = false;
    }
  },

  // Update repo
  async updateRepo() {
    this.isUpdating = true;
    this.error = null;

    try {
      const res = await fetchApi("/api/kali/update", { method: "POST" });
      if (!res || !res.ok) throw new Error("Repo update failed");
      await this.refresh();
    } catch (e) {
      this.error = "Repository update failed: " + e.message;
    } finally {
      this.isUpdating = false;
    }
  },

  // Helpers
  getCategoryIcon(cat) {
    return CATEGORY_ICONS[cat] || "category";
  },

  getCategoryColor(cat) {
    return CATEGORY_COLORS[cat] || "#64748b";
  },

  formatCategoryName(cat) {
    return (cat || "")
      .replace(/-/g, " ")
      .replace(/\b\w/g, c => c.toUpperCase());
  },

  isToolInstalled(name) {
    return this.installedTools.some(t => (t.name || t) === name);
  },

  // Computed
  get totalTools() {
    return 600;
  },

  get installedCount() {
    return this.installedTools.length;
  },

  get categoryCount() {
    return this.categories.length || 14;
  },

  get repoConfigured() {
    return this.status.kali_repo_configured || this.status.repo_configured;
  },

  get displayTools() {
    if (this.searchResults.length > 0) return this.searchResults;
    if (this.tools.length > 0) return this.tools;
    return [];
  },
};

export const store = createStore("kaliStore", model);

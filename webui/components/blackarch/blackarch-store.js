import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const CATEGORY_ICONS = {
  "blackarch-webapp": "language",
  "blackarch-scanner": "radar",
  "blackarch-proxy": "vpn_key",
  "blackarch-windows": "desktop_windows",
  "blackarch-dos": "block",
  "blackarch-cracker": "lock_open",
  "blackarch-disassembler": "memory",
  "blackarch-sniffer": "wifi_tethering",
  "blackarch-voip": "phone",
  "blackarch-exploitation": "bug_report",
  "blackarch-recon": "search",
  "blackarch-spoof": "masks",
  "blackarch-forensic": "fingerprint",
  "blackarch-networking": "hub",
  "blackarch-reversing": "settings_backup_restore",
  "blackarch-mobile": "smartphone",
  "blackarch-wireless": "wifi",
  "blackarch-radio": "radio",
  "blackarch-fuzzer": "shuffle",
  "blackarch-binary": "data_object",
  "blackarch-backdoor": "door_back",
  "blackarch-social": "people",
  "blackarch-automation": "smart_toy",
  "blackarch-crypto": "enhanced_encryption",
  "blackarch-honeypot": "hive",
  "blackarch-ai": "psychology",
  "blackarch-decompiler": "code_off",
  "blackarch-code-audit": "code",
  "blackarch-misc": "category",
  "blackarch-wordlist": "dictionary",
  "blackarch-bluetooth": "bluetooth",
  "blackarch-database": "storage",
  "blackarch-defensive": "shield",
  "blackarch-hardware": "developer_board",
  "blackarch-tunnel": "route",
  "blackarch-malware": "coronavirus",
  "blackarch-fingerprint": "fingerprint",
  "blackarch-automobile": "directions_car",
  "blackarch-drone": "flight",
};

const CATEGORY_COLORS = {
  "blackarch-exploitation": "#ef4444",
  "blackarch-backdoor": "#dc2626",
  "blackarch-malware": "#b91c1c",
  "blackarch-dos": "#f87171",
  "blackarch-cracker": "#fb923c",
  "blackarch-fuzzer": "#f97316",
  "blackarch-defensive": "#3b82f6",
  "blackarch-forensic": "#60a5fa",
  "blackarch-honeypot": "#2563eb",
  "blackarch-crypto": "#818cf8",
  "blackarch-recon": "#eab308",
  "blackarch-scanner": "#facc15",
  "blackarch-sniffer": "#fbbf24",
  "blackarch-fingerprint": "#a3e635",
  "blackarch-webapp": "#22c55e",
  "blackarch-networking": "#14b8a6",
  "blackarch-wireless": "#06b6d4",
  "blackarch-bluetooth": "#0ea5e9",
  "blackarch-radio": "#8b5cf6",
  "blackarch-social": "#ec4899",
  "blackarch-mobile": "#f43f5e",
  "blackarch-voip": "#a855f7",
  "blackarch-proxy": "#6366f1",
  "blackarch-tunnel": "#7c3aed",
  "blackarch-reversing": "#d946ef",
  "blackarch-disassembler": "#c084fc",
  "blackarch-decompiler": "#a78bfa",
  "blackarch-binary": "#94a3b8",
  "blackarch-code-audit": "#34d399",
  "blackarch-automation": "#2dd4bf",
  "blackarch-ai": "#f43f5e",
  "blackarch-database": "#f59e0b",
  "blackarch-hardware": "#78716c",
  "blackarch-windows": "#38bdf8",
  "blackarch-wordlist": "#a1a1aa",
  "blackarch-misc": "#71717a",
  "blackarch-automobile": "#fbbf24",
  "blackarch-drone": "#4ade80",
  "blackarch-spoof": "#fb7185",
};

const model = {
  _initialized: false,
  _refreshTimer: null,

  // State
  status: { os: "", pacman: false, repo_configured: false, installed_count: 0 },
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
        this._fetchJson("/api/blackarch/status"),
        this._fetchJson("/api/blackarch/categories"),
        this._fetchJson("/api/blackarch/installed"),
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
      const data = await this._fetchJson("/api/blackarch/categories/" + encodeURIComponent(cat));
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
      const data = await this._fetchJson("/api/blackarch/tools?" + params.toString());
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
      const data = await this._fetchJson("/api/blackarch/tools/" + encodeURIComponent(name));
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
      const res = await fetchApi("/api/blackarch/install", {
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
      const res = await fetchApi("/api/blackarch/run", {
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
      const data = await this._fetchJson("/api/blackarch/suggest?" + params.toString());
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
      const res = await fetchApi("/api/blackarch/update", { method: "POST" });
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
    return CATEGORY_ICONS[cat] || CATEGORY_ICONS["blackarch-" + cat] || "category";
  },

  getCategoryColor(cat) {
    return CATEGORY_COLORS[cat] || CATEGORY_COLORS["blackarch-" + cat] || "#64748b";
  },

  formatCategoryName(cat) {
    return (cat || "")
      .replace("blackarch-", "")
      .replace(/-/g, " ")
      .replace(/\b\w/g, c => c.toUpperCase());
  },

  isToolInstalled(name) {
    return this.installedTools.some(t => (t.name || t) === name);
  },

  // Computed
  get totalTools() {
    return 2850;
  },

  get installedCount() {
    return this.installedTools.length;
  },

  get categoryCount() {
    return this.categories.length || 39;
  },

  get repoConfigured() {
    return this.status.blackarch_repo_configured || this.status.repo_configured;
  },

  get displayTools() {
    if (this.searchResults.length > 0) return this.searchResults;
    if (this.tools.length > 0) return this.tools;
    return [];
  },
};

export const store = createStore("blackarchStore", model);

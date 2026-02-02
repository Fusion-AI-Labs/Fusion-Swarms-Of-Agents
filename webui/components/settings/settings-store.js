import { createStore } from "/js/AlpineStore.js";
import * as API from "/js/api.js";
import { store as notificationStore } from "/components/notifications/notification-store.js";

// Constants
const VIEW_MODE_STORAGE_KEY = "settingsActiveTab";
const DEFAULT_TAB = "agent";

// Field button actions (field id -> modal path)
const FIELD_BUTTON_MODAL_BY_ID = Object.freeze({
  mcp_servers_config: "settings/mcp/client/mcp-servers.html",
  backup_create: "settings/backup/backup.html",
  backup_restore: "settings/backup/restore.html",
  show_a2a_connection: "settings/a2a/a2a-connection.html",
  external_api_examples: "settings/external/api-examples.html",
});

// Helper for toasts
function toast(text, type = "info", timeout = 5000) {
  notificationStore.addFrontendToastOnly(type, text, "", timeout / 1000);
}

// Settings Store
const model = {
  // State
  isLoading: false,
  error: null,
  settings: null,
  additional: null,
  
  // Tab state
  _activeTab: DEFAULT_TAB,
  get activeTab() {
    return this._activeTab;
  },
  set activeTab(value) {
    const previous = this._activeTab;
    this._activeTab = value;
    this.applyActiveTab(previous, value);
  },

  // Lifecycle
  init() {
    // Restore persisted tab
    try {
      const saved = localStorage.getItem(VIEW_MODE_STORAGE_KEY);
      if (saved) this._activeTab = saved;
    } catch {}
  },

  async onOpen() {
    this.error = null;
    this.isLoading = true;
    
    try {
      const response = await API.callJsonApi("settings_get", null);
      if (response && response.settings) {
        this.settings = response.settings;
        this.additional = response.additional || null;
      } else {
        throw new Error("Invalid settings response");
      }
    } catch (e) {
      console.error("Failed to load settings:", e);
      this.error = e.message || "Failed to load settings";
      toast("Failed to load settings", "error");
    } finally {
      this.isLoading = false;
    }

    // Trigger tab activation for current tab
    this.applyActiveTab(null, this._activeTab);
  },

  cleanup() {
    this.settings = null;
    this.additional = null;
    this.error = null;
    this.isLoading = false;
  },

  // Tab management
  applyActiveTab(previous, current) {
    // Persist
    try {
      localStorage.setItem(VIEW_MODE_STORAGE_KEY, current);
    } catch {}
  },

  switchTab(tabName) {
    this.activeTab = tabName;
  },



  get apiKeyProviders() {
    const seen = new Set();
    const options = [];
    const addProvider = (prov) => {
      if (!prov?.value) return;
      const key = prov.value.toLowerCase();
      if (seen.has(key)) return;
      seen.add(key);
      options.push({ value: prov.value, label: prov.label || prov.value });
    };
    (this.additional?.chat_providers || []).forEach(addProvider);
    (this.additional?.embedding_providers || []).forEach(addProvider);
    options.sort((a, b) => a.label.localeCompare(b.label));
    return options;
  },

  // Save settings
  async saveSettings() {
    if (!this.settings) {
      toast("No settings to save", "warning");
      return false;
    }

    this.isLoading = true;
    try {
      const response = await API.callJsonApi("settings_set", { settings: this.settings });
      if (response && response.settings) {
        this.settings = response.settings;
        this.additional = response.additional || this.additional;
        toast("Settings saved successfully", "success");
        document.dispatchEvent(
          new CustomEvent("settings-updated", { detail: response.settings })
        );
        return true;
      } else {
        throw new Error("Failed to save settings");
      }
    } catch (e) {
      console.error("Failed to save settings:", e);
      toast("Failed to save settings: " + e.message, "error");
      return false;
    } finally {
      this.isLoading = false;
    }
  },

  // Close the modal
  closeSettings() {
    window.closeModal("settings/settings.html");
  },

  // Save and close
  async saveAndClose() {
    const success = await this.saveSettings();
    if (success) {
      this.closeSettings();
    }
  },

  // Field helpers for external components
  // Handle button field clicks (opens sub-modals)
  async handleFieldButton(field) {
    const modalPath = FIELD_BUTTON_MODAL_BY_ID[field?.id];
    if (modalPath) window.openModal(modalPath);
  },

  // Open settings modal from external callers
  async open(initialTab = null) {
    if (initialTab) {
      this._activeTab = initialTab;
    }
    await window.openModal("settings/settings.html");
  },

  // ============================================================================
  // RULES MANAGEMENT
  // ============================================================================
  async fetchRules() {
    try {
      const response = await API.callJsonApi("/api/settings/rules", null, "GET");
      return Array.isArray(response) ? response : (response.rules || []);
    } catch (e) {
      console.error("Failed to fetch rules:", e);
      return [];
    }
  },

  async saveRule(rule) {
    const url = rule.id ? `/api/settings/rules/${rule.id}` : "/api/settings/rules";
    const method = rule.id ? "PUT" : "POST";
    return await API.callJsonApi(url, rule, method);
  },

  async deleteRule(id) {
    return await API.callJsonApi(`/api/settings/rules/${id}`, null, "DELETE");
  },

  // ============================================================================
  // HOOKS MANAGEMENT
  // ============================================================================
  async fetchHooks() {
    try {
      const response = await API.callJsonApi("/api/settings/hooks", null, "GET");
      return Array.isArray(response) ? response : (response.hooks || []);
    } catch (e) {
      console.error("Failed to fetch hooks:", e);
      return [];
    }
  },

  async saveHook(hook) {
    const url = hook.id ? `/api/settings/hooks/${hook.id}` : "/api/settings/hooks";
    const method = hook.id ? "PUT" : "POST";
    return await API.callJsonApi(url, hook, method);
  },

  async deleteHook(id) {
    return await API.callJsonApi(`/api/settings/hooks/${id}`, null, "DELETE");
  },

  async testHook(id) {
    return await API.callJsonApi(`/api/settings/hooks/${id}/test`, null, "POST");
  },

  // ============================================================================
  // SKILLS MANAGEMENT
  // ============================================================================
  async fetchSkills() {
    try {
      const response = await API.callJsonApi("/api/settings/skills", null, "GET");
      return Array.isArray(response) ? response : (response.skills || []);
    } catch (e) {
      console.error("Failed to fetch skills:", e);
      return [];
    }
  },

  async toggleSkill(name, enabled) {
    return await API.callJsonApi(`/api/settings/skills/${name}/toggle`, { enabled }, "POST");
  },

  async saveSkill(skill) {
    return await API.callJsonApi(`/api/settings/skills/${skill.name}`, skill, "PUT");
  },

  // ============================================================================
  // EXECUTION MODES
  // ============================================================================
  async fetchExecutionModes() {
    try {
      const response = await API.callJsonApi("/api/settings/modes", null, "GET");
      return Array.isArray(response) ? response : (response.modes || []);
    } catch (e) {
      console.error("Failed to fetch execution modes:", e);
      return [];
    }
  },

  async setExecutionMode(mode) {
    return await API.callJsonApi("/api/settings/modes/active", { mode }, "PUT");
  },

  async saveModeConfig(modeName, config) {
    return await API.callJsonApi(`/api/settings/modes/${modeName}`, config, "PUT");
  },

  // ============================================================================
  // VERIFICATION CONFIG
  // ============================================================================
  async fetchVerificationConfig() {
    try {
      return await API.callJsonApi("/api/settings/verification", null, "GET");
    } catch (e) {
      console.error("Failed to fetch verification config:", e);
      return null;
    }
  },

  async updateVerification(config) {
    return await API.callJsonApi("/api/settings/verification", config, "PUT");
  },

  // ============================================================================
  // CACHE CONFIG
  // ============================================================================
  async fetchCacheConfig() {
    try {
      return await API.callJsonApi("/api/settings/cache", null, "GET");
    } catch (e) {
      console.error("Failed to fetch cache config:", e);
      return null;
    }
  },

  async updateCache(config) {
    return await API.callJsonApi("/api/settings/cache", config, "PUT");
  },

  async clearCache() {
    return await API.callJsonApi("/api/settings/cache/clear", null, "POST");
  },

  // ============================================================================
  // VECTOR CONFIG
  // ============================================================================
  async fetchVectorConfig() {
    try {
      return await API.callJsonApi("/api/settings/vector", null, "GET");
    } catch (e) {
      console.error("Failed to fetch vector config:", e);
      return null;
    }
  },

  async updateVector(config) {
    return await API.callJsonApi("/api/settings/vector", config, "PUT");
  },

  async reindexVector() {
    return await API.callJsonApi("/api/settings/vector/reindex", null, "POST");
  },

  // ============================================================================
  // BACKUP/RESTORE
  // ============================================================================
  async fetchBackups() {
    try {
      const response = await API.callJsonApi("/api/settings/backups", null, "GET");
      return Array.isArray(response) ? response : (response.backups || []);
    } catch (e) {
      console.error("Failed to fetch backups:", e);
      return [];
    }
  },

  async createBackup() {
    return await API.callJsonApi("/api/settings/backups/create", null, "POST");
  },

  async restoreBackup(backupId) {
    return await API.callJsonApi(`/api/settings/backups/${backupId}/restore`, null, "POST");
  },

  async deleteBackup(backupId) {
    return await API.callJsonApi(`/api/settings/backups/${backupId}`, null, "DELETE");
  },
};

const store = createStore("settingsStore", model);

export { store };


import { createStore } from "/js/AlpineStore.js";
import { fetchApi } from "/js/api.js";

const _fetch = fetchApi;

const model = {
  _initialized: false,
  _refreshTimer: null,

  rules: [],
  hooks: [],
  skills: [],
  executionModes: [],
  verificationConfig: {
    level: "standard",
    autoVerify: true,
    browserVerification: false,
    maxRounds: 3,
    verificationModel: "",
  },
  cacheConfig: {
    enabled: true,
    ttl: 3600,
    maxEntries: 1000,
    stats: { hitRate: 0, size: 0, entries: 0, tokensSaved: 0, costSaved: 0, history: [] },
    recentEntries: [],
  },
  vectorConfig: {
    embeddingModel: "",
    chunkSize: 512,
    overlap: 64,
    indexStatus: "idle",
    collections: [],
  },
  speechConfig: {
    ttsProvider: "xai",  // xAI ONLY
    sttProvider: "xai",
    xaiApiKey: "",
    xaiVoice: "Ara",
  },

  activeTab: "rules",
  selectedRule: null,
  loading: true,
  error: null,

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
        this._fetchJson("/api/settings/rules"),
        this._fetchJson("/api/settings/hooks"),
        this._fetchJson("/api/settings/skills"),
        this._fetchJson("/api/settings/modes"),
        this._fetchJson("/api/settings/verification"),
        this._fetchJson("/api/settings/cache"),
        this._fetchJson("/api/settings/vector"),
      ]);

      if (results[0].status === "fulfilled") {
        const data = results[0].value;
        this.rules = Array.isArray(data) ? data : (data.rules || []);
      }
      if (results[1].status === "fulfilled") {
        const data = results[1].value;
        this.hooks = Array.isArray(data) ? data : (data.hooks || []);
      }
      if (results[2].status === "fulfilled") {
        const data = results[2].value;
        this.skills = Array.isArray(data) ? data : (data.skills || []);
      }
      if (results[3].status === "fulfilled") {
        const data = results[3].value;
        this.executionModes = Array.isArray(data) ? data : (data.modes || []);
      }
      if (results[4].status === "fulfilled") {
        Object.assign(this.verificationConfig, results[4].value || {});
      }
      if (results[5].status === "fulfilled") {
        const data = results[5].value || {};
        if (data.enabled !== undefined) this.cacheConfig.enabled = data.enabled;
        if (data.ttl !== undefined) this.cacheConfig.ttl = data.ttl;
        if (data.maxEntries !== undefined) this.cacheConfig.maxEntries = data.maxEntries;
        if (data.stats) Object.assign(this.cacheConfig.stats, data.stats);
        if (data.recentEntries) this.cacheConfig.recentEntries = data.recentEntries;
      }
      if (results[6].status === "fulfilled") {
        Object.assign(this.vectorConfig, results[6].value || {});
      }

      // Sync speech config from customSpeech store (source of truth)
      const cs = window.Alpine?.store("customSpeech");
      if (cs) {
        this.speechConfig.ttsProvider = cs.tts_provider || "xai";
        this.speechConfig.sttProvider = cs.stt_provider || "xai";
        this.speechConfig.xaiApiKey = cs.xai_api_key || "";
        this.speechConfig.elevenlabsApiKey = cs.elevenlabs_api_key || "";
        this.speechConfig.openaiApiKey = cs.openai_api_key || "";
        this.speechConfig.xaiVoice = cs.xai_voice || "Ara";
        this.speechConfig.openaiVoice = cs.openai_voice || "alloy";
        this.speechConfig.elevenlabsVoiceId = cs.elevenlabs_voice_id || "21m00Tcm4TlvDq8ikWAM";
      }
    } catch (e) {
      this.error = e.message;
    } finally {
      this.loading = false;
    }
  },

  async _fetchJson(url) {
    const res = await _fetch(url);
    if (!res || !res.ok) throw new Error(url + " failed");
    return res.json();
  },

  setTab(tab) {
    this.activeTab = tab;
  },

  // --- Rules ---
  async saveRule(rule) {
    try {
      const res = await _fetch("/api/settings/rules" + (rule.id ? "/" + rule.id : ""), {
        method: rule.id ? "PUT" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(rule),
      });
      if (!res || !res.ok) throw new Error("Failed to save rule");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async deleteRule(id) {
    try {
      const res = await _fetch("/api/settings/rules/" + id, { method: "DELETE" });
      if (!res || !res.ok) throw new Error("Failed to delete rule");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  // --- Hooks ---
  async saveHook(hook) {
    try {
      const res = await _fetch("/api/settings/hooks" + (hook.id ? "/" + hook.id : ""), {
        method: hook.id ? "PUT" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(hook),
      });
      if (!res || !res.ok) throw new Error("Failed to save hook");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async deleteHook(id) {
    try {
      const res = await _fetch("/api/settings/hooks/" + id, { method: "DELETE" });
      if (!res || !res.ok) throw new Error("Failed to delete hook");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async testHook(id) {
    try {
      const res = await _fetch("/api/settings/hooks/" + id + "/test", { method: "POST" });
      if (!res || !res.ok) throw new Error("Failed to test hook");
      return await res.json();
    } catch (e) {
      this.error = e.message;
      return null;
    }
  },

  // --- Skills ---
  async toggleSkill(name) {
    const skill = this.skills.find(s => s.name === name);
    if (!skill) return;
    try {
      const res = await _fetch("/api/settings/skills/" + name + "/toggle", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ enabled: !skill.enabled }),
      });
      if (!res || !res.ok) throw new Error("Failed to toggle skill");
      skill.enabled = !skill.enabled;
    } catch (e) {
      this.error = e.message;
    }
  },

  async saveSkill(skill) {
    try {
      const res = await _fetch("/api/settings/skills/" + skill.name, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(skill),
      });
      if (!res || !res.ok) throw new Error("Failed to save skill");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  // --- Execution Modes ---
  async setMode(mode) {
    try {
      const res = await _fetch("/api/settings/modes/active", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mode }),
      });
      if (!res || !res.ok) throw new Error("Failed to set mode");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  async saveModeConfig(modeName, config) {
    try {
      const res = await _fetch("/api/settings/modes/" + modeName, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      });
      if (!res || !res.ok) throw new Error("Failed to save mode config");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  // --- Verification ---
  async updateVerification(config) {
    try {
      const res = await _fetch("/api/settings/verification", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      });
      if (!res || !res.ok) throw new Error("Failed to update verification");
      Object.assign(this.verificationConfig, config);
    } catch (e) {
      this.error = e.message;
    }
  },

  // --- Cache ---
  async updateCache(config) {
    try {
      const res = await _fetch("/api/settings/cache", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      });
      if (!res || !res.ok) throw new Error("Failed to update cache config");
      Object.assign(this.cacheConfig, config);
    } catch (e) {
      this.error = e.message;
    }
  },

  async clearCache() {
    try {
      const res = await _fetch("/api/settings/cache/clear", { method: "POST" });
      if (!res || !res.ok) throw new Error("Failed to clear cache");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
    }
  },

  // --- Speech ---
  async saveSpeechSettings() {
    try {
      const cfg = this.speechConfig;
      const body = {
        tts_provider: cfg.ttsProvider,
        stt_provider: cfg.sttProvider,
        xai_api_key: cfg.xaiApiKey,
        elevenlabs_api_key: cfg.elevenlabsApiKey,
        openai_api_key: cfg.openaiApiKey,
        xai_voice: cfg.xaiVoice,
        openai_voice: cfg.openaiVoice,
        elevenlabs_voice_id: cfg.elevenlabsVoiceId,
      };
      const res = await _fetch("/settings_save", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!res || !res.ok) throw new Error("Failed to save speech settings");
      // Sync to customSpeech store if available
      const cs = window.Alpine?.store("customSpeech");
      if (cs) {
        cs.tts_provider = cfg.ttsProvider;
        cs.stt_provider = cfg.sttProvider;
        cs.xai_api_key = cfg.xaiApiKey;
        cs.elevenlabs_api_key = cfg.elevenlabsApiKey;
        cs.openai_api_key = cfg.openaiApiKey;
        cs.xai_voice = cfg.xaiVoice;
        cs.openai_voice = cfg.openaiVoice;
        cs.elevenlabs_voice_id = cfg.elevenlabsVoiceId;
      }
    } catch (e) {
      this.error = e.message;
    }
  },

  // --- Vector ---
  async updateVector(config) {
    try {
      const res = await _fetch("/api/settings/vector", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      });
      if (!res || !res.ok) throw new Error("Failed to update vector config");
      Object.assign(this.vectorConfig, config);
    } catch (e) {
      this.error = e.message;
    }
  },

  async reindex() {
    try {
      this.vectorConfig.indexStatus = "indexing";
      const res = await _fetch("/api/settings/vector/reindex", { method: "POST" });
      if (!res || !res.ok) throw new Error("Failed to reindex");
      await this.refresh();
    } catch (e) {
      this.error = e.message;
      this.vectorConfig.indexStatus = "error";
    }
  },
};

export const store = createStore("settingsDashStore", model);

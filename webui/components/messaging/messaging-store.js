import { createStore } from "/js/AlpineStore.js";

const API = globalThis.fetchApi || globalThis.fetch;

const CHANNELS = [
  // Built-in
  { id: "webchat",     name: "WebChat",       icon: "language",          tier: "built-in" },
  // Major messaging
  { id: "whatsapp",    name: "WhatsApp",      icon: "chat",              tier: "major" },
  { id: "telegram",    name: "Telegram",      icon: "send",              tier: "major" },
  { id: "slack",       name: "Slack",         icon: "tag",               tier: "major" },
  { id: "discord",     name: "Discord",       icon: "headset_mic",       tier: "major" },
  { id: "google_chat", name: "Google Chat",   icon: "forum",             tier: "major" },
  { id: "signal",      name: "Signal",        icon: "lock",              tier: "privacy" },
  { id: "imessage",    name: "iMessage",      icon: "sms",               tier: "apple" },
  { id: "messages",    name: "Messages (RCS)", icon: "mms",              tier: "mobile" },
  { id: "teams",       name: "MS Teams",      icon: "groups",            tier: "enterprise" },
  { id: "matrix",      name: "Matrix",        icon: "hub",               tier: "open" },
  // Email
  { id: "gmail",       name: "Gmail",         icon: "mail",              tier: "email" },
  { id: "email",       name: "Email (SMTP)",  icon: "alternate_email",   tier: "email" },
  // Telephony
  { id: "sms",         name: "SMS/Twilio",    icon: "textsms",           tier: "telephony" },
  { id: "phone",       name: "Phone Call",    icon: "call",              tier: "telephony" },
  { id: "mobile",      name: "Mobile Push",   icon: "phone_android",     tier: "mobile" },
];

const messagingStoreModel = {
  _initialized: false,
  _refreshTimer: null,

  // State
  channels: CHANNELS.map(ch => ({
    ...ch,
    status: "disconnected",
    connected: false,
    config: {},
    sessions: 0,
    messages_24h: 0,
  })),
  routingRules: [],
  allowlist: [],
  sessions: [],
  activeTab: "channels",
  selectedChannel: null,
  loading: true,
  error: null,

  // Lifecycle
  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.refresh();
    this._refreshTimer = setInterval(() => this.refresh(), 15000);
  },

  destroy() {
    if (this._refreshTimer) clearInterval(this._refreshTimer);
    this._refreshTimer = null;
    this._initialized = false;
  },

  // Data
  async refresh() {
    try {
      const results = await Promise.allSettled([
        this._fetch("/api/gateway/channels"),
        this._fetch("/api/gateway/routing"),
        this._fetch("/api/gateway/sessions"),
      ]);

      if (results[0].status === "fulfilled" && results[0].value.channels) {
        const live = results[0].value.channels;
        this.channels = CHANNELS.map(ch => {
          const match = live.find(l => l.id === ch.id || l.name === ch.name);
          return {
            ...ch,
            status: match?.status || "disconnected",
            connected: match?.status === "connected",
            config: match?.config || {},
            sessions: match?.sessions || 0,
            messages_24h: match?.messages_24h || 0,
          };
        });
      }

      if (results[1].status === "fulfilled") {
        this.routingRules = results[1].value.rules || [];
        this.allowlist = results[1].value.allowlist || [];
      }
      if (results[2].status === "fulfilled") {
        this.sessions = results[2].value.sessions || [];
      }

      this.loading = false;
      this.error = null;
    } catch (e) {
      this.error = e.message || "Failed to fetch";
      this.loading = false;
    }
  },

  async _fetch(url) {
    const res = await API(url, { method: "GET", headers: { "Content-Type": "application/json" } });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  },

  // Actions
  selectChannel(channelId) {
    this.selectedChannel = channelId;
  },

  setTab(tab) {
    this.activeTab = tab;
  },

  async saveChannelConfig(channelId, config) {
    try {
      await API('/api/gateway/channels/' + channelId + '/config', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config),
      });
      await this.refresh();
    } catch (e) {
      this.error = e.message || 'Failed to save config';
      throw e;
    }
  },

  async testChannelConnection(channelId) {
    try {
      const res = await API('/api/gateway/channels/' + channelId + '/test', { method: 'POST' });
      return await res.json();
    } catch (e) {
      return { ok: false, error: e.message };
    }
  },

  // Computed
  get connectedCount() {
    return this.channels.filter(c => c.connected).length;
  },

  get totalMessages() {
    return this.channels.reduce((sum, c) => sum + (c.messages_24h || 0), 0);
  },

  get totalSessions() {
    return this.channels.reduce((sum, c) => sum + (c.sessions || 0), 0);
  },

  getChannel(id) {
    return this.channels.find(c => c.id === id) || null;
  },

  getStatusClass(status) {
    if (status === "connected") return "status-connected";
    if (status === "error") return "status-error";
    return "status-disconnected";
  },
};

const store = createStore("messagingStore", messagingStoreModel);
export { store };

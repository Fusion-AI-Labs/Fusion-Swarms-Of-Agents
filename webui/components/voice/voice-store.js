import { createStore } from "/js/AlpineStore.js";

const API = globalThis.fetchApi || globalThis.fetch;

const voiceStoreModel = {
  _initialized: false,
  _refreshTimer: null,

  // State
  activeTab: "profiles",
  loading: true,
  error: null,

  // Voice profiles
  profiles: [],
  activeProfile: null,

  // Wake word
  wakeWord: {
    enabled: false,
    phrase: "Hey Fusion",
    sensitivity: 0.5,
    engine: "porcupine",
    status: "inactive",
  },

  // STT
  stt: {
    engine: "whisper",
    model: "base",
    language: "en",
    streaming: true,
    vad_enabled: true,
    vad_threshold: 0.5,
    status: "ready",
  },

  // TTS
  tts: {
    engine: "kokoro",
    voice: "default",
    speed: 1.0,
    pitch: 1.0,
    volume: 0.8,
    streaming: true,
    status: "ready",
    voices: [],
  },

  // Realtime voice
  realtime: {
    connected: false,
    mode: "push_to_talk",
    audio_format: "pcm16",
    noise_reduction: true,
    interrupt_handling: true,
    latency_ms: 0,
  },

  // Camera
  camera: {
    enabled: false,
    device: null,
    devices: [],
    resolution: "720p",
    status: "inactive",
  },

  // Screen
  screen: {
    recording: false,
    format: "webm",
    fps: 30,
    duration_s: 0,
  },

  // Location
  location: {
    enabled: false,
    latitude: null,
    longitude: null,
    accuracy: null,
    lastUpdate: null,
  },

  // Push notifications
  notifications: {
    enabled: false,
    permission: "default",
    subscription: null,
    channels: [],
  },

  // Lifecycle
  init() {
    if (this._initialized) return;
    this._initialized = true;
    this.refresh();
    this._refreshTimer = setInterval(() => this.refresh(), 10000);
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
        this._fetch("/api/voice/status"),
        this._fetch("/api/voice/profiles"),
      ]);

      if (results[0].status === "fulfilled") {
        const s = results[0].value;
        if (s.wake_word) Object.assign(this.wakeWord, s.wake_word);
        if (s.stt) Object.assign(this.stt, s.stt);
        if (s.tts) Object.assign(this.tts, s.tts);
        if (s.realtime) Object.assign(this.realtime, s.realtime);
        if (s.camera) Object.assign(this.camera, s.camera);
        if (s.screen) Object.assign(this.screen, s.screen);
        if (s.location) Object.assign(this.location, s.location);
        if (s.notifications) Object.assign(this.notifications, s.notifications);
      }

      if (results[1].status === "fulfilled") {
        this.profiles = results[1].value.profiles || [];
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
  setTab(tab) {
    this.activeTab = tab;
  },

  async toggleWakeWord() {
    this.wakeWord.enabled = !this.wakeWord.enabled;
    await this._post("/api/voice/wake-word", { enabled: this.wakeWord.enabled });
  },

  async testTTS(text) {
    await this._post("/api/voice/tts/test", { text: text || "Hello, I am Fusion." });
  },

  async saveSettings(section) {
    const payload = {};
    if (section === "stt" || !section) payload.stt = { ...this.stt };
    if (section === "tts" || !section) payload.tts = { ...this.tts };
    if (section === "wakeword" || !section) payload.wake_word = { ...this.wakeWord };
    if (section === "realtime" || !section) payload.realtime = { ...this.realtime };
    if (section === "camera" || !section) payload.camera = { ...this.camera };
    if (section === "screen" || !section) payload.screen = { ...this.screen };
    if (section === "location" || !section) payload.location = { ...this.location };
    if (section === "notifications" || !section) payload.notifications = { ...this.notifications };
    await this._post("/api/voice/settings", payload);
    await this.refresh();
  },

  async toggleCamera() {
    this.camera.enabled = !this.camera.enabled;
    await this._post("/api/voice/camera", { enabled: this.camera.enabled });
  },

  async toggleLocation() {
    this.location.enabled = !this.location.enabled;
    await this._post("/api/voice/location", { enabled: this.location.enabled });
  },

  async toggleNotifications() {
    this.notifications.enabled = !this.notifications.enabled;
    await this._post("/api/voice/notifications", { enabled: this.notifications.enabled });
  },

  async _post(url, data) {
    try {
      await API(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
    } catch (e) {
      this.error = e.message;
    }
  },

  // Computed
  get isListening() {
    return this.wakeWord.enabled && this.wakeWord.status === "listening";
  },

  get isSpeaking() {
    return this.tts.status === "speaking";
  },

  get voiceReady() {
    return this.stt.status === "ready" && this.tts.status === "ready";
  },
};

const store = createStore("voiceStore", voiceStoreModel);
export { store };

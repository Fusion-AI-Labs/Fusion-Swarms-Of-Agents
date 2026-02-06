/**
 * Standby Mode — Power-saving idle detection for Fusion Swarms.
 *
 * Two-tier power management:
 *
 *   Tier 1 — MODEL POWER-DOWN (900 s / 15 min idle):
 *     Unloads all running Ollama models to free GPU VRAM and RAM.
 *     The UI stays fully active.
 *
 *   Tier 2 — FULL STANDBY (1800 s / 30 min idle):
 *     1. Pauses ALL store refresh timers (commandCenter, providers, etc.)
 *     2. Disconnects the SocketIO WebSocket
 *     3. Stops the main poll loop (sets a global flag)
 *     4. Dims the UI with a sleek standby overlay
 *
 * Any keystroke, mouse move, click, touch, or scroll instantly wakes
 * the system and restores full operation.
 */

import { createStore } from "/js/AlpineStore.js";

const MODEL_POWERDOWN_TIMEOUT = 900_000;   // 15 minutes — unload models
const IDLE_TIMEOUT             = 1_800_000;  // 30 minutes — full standby

// ---------------------------------------------------------------------------
// Track which stores we paused so we can resume only those
// ---------------------------------------------------------------------------
const _pausedStores = new Set();

const OLLAMA_HOST = "http://localhost:11434";

// ---------------------------------------------------------------------------
// Module-level async helpers — avoids 'this' proxy issues inside Alpine store
// ---------------------------------------------------------------------------

async function _doPowerDown(store) {
  try {
    // Use backend proxy (same-origin, no CORS issues)
    // Falls back to direct Ollama if backend unavailable
    // Silent — only log if models were actually unloaded

    let resp;
    try {
      resp = await fetch("/api/models/powerdown", { method: "POST" });
    } catch (_) {
      console.warn("[Standby] Backend unreachable, trying Ollama direct...");
      resp = null;
    }

    // Backend proxy worked
    if (resp && resp.ok) {
      const data = await resp.json();
      store._poweredDownModels = data.unloaded || [];
      const vram = data.vram_freed_bytes || 0;
      const ram = data.ram_freed_bytes || 0;
      if (store._poweredDownModels.length > 0) {
        console.log(
          `[Standby] Done — unloaded ${store._poweredDownModels.length} model(s), ` +
          `freed ~${Math.round(vram / 1048576)}MB VRAM, ~${Math.round(ram / 1048576)}MB RAM`
        );
      }
      return;
    }

    // Fallback: call Ollama directly (works if OLLAMA_ORIGINS=* is set)
    console.log("[Standby] Trying direct Ollama power-down...");
    try {
      const psResp = await fetch(`${OLLAMA_HOST}/api/ps`);
      if (!psResp.ok) return;
      const psData = await psResp.json();
      const running = psData.models || [];

      if (running.length === 0) {
        console.log("[Standby] No models loaded");
        return;
      }

      const unloaded = [];
      for (const m of running) {
        const name = m.name || m.model || "";
        if (!name) continue;
        try {
          const r = await fetch(`${OLLAMA_HOST}/api/generate`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ model: name, prompt: "", keep_alive: 0, stream: false }),
          });
          if (r.ok) unloaded.push(name);
        } catch (_) { /* skip */ }
      }
      store._poweredDownModels = unloaded;
      console.log(`[Standby] Direct unload: ${unloaded.length} model(s)`);
    } catch (e) {
      console.warn("[Standby] Direct Ollama also failed:", e.message);
    }
  } catch (e) {
    console.error("[Standby] Model power-down error:", e);
  }
}

async function _doReloadModels(models) {
  if (!models || models.length === 0) return;

  const first = models[0];
  console.log(`[Standby] Waking — preloading model: ${first}`);

  // Try backend first, then direct
  try {
    const resp = await fetch("/api/models/wakeup", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ models }),
    });
    if (resp.ok) {
      console.log(`[Standby] Preloaded ${first} via backend`);
      return;
    }
  } catch (_) { /* fall through */ }

  try {
    const resp = await fetch(`${OLLAMA_HOST}/api/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ model: first, prompt: "", keep_alive: "5m", stream: false }),
    });
    if (resp.ok) console.log(`[Standby] Preloaded ${first} via direct Ollama`);
  } catch (e) {
    console.warn("[Standby] Model wake-up failed:", e.message);
  }
}

// ---------------------------------------------------------------------------

const model = {
  _initialized: false,
  isStandby: false,
  modelsPoweredDown: false,
  idleSeconds: 0,
  _idleTimer: null,
  _countdownTimer: null,
  _lastActivity: Date.now(),
  _poweredDownModels: [],   // names of models we unloaded

  init() {
    if (this._initialized) return;
    this._initialized = true;

    // Listen for ANY user interaction
    const events = ["keydown", "mousedown", "mousemove", "touchstart", "scroll", "wheel", "pointerdown"];
    const wake = () => this._onActivity();

    events.forEach((evt) => {
      document.addEventListener(evt, wake, { passive: true, capture: true });
    });

    // Also listen on window focus (e.g. user switches back to this tab)
    window.addEventListener("focus", wake);

    // Start the idle check
    this._startIdleCheck();
  },

  // -----------------------------------------------------------------------
  // Activity detected — wake up if in standby, reset timer
  // -----------------------------------------------------------------------
  _onActivity() {
    this._lastActivity = Date.now();
    this.idleSeconds = 0;

    if (this.isStandby) {
      this._wake();
    }
    if (this.modelsPoweredDown) {
      this._reloadModels();
    }
  },

  // -----------------------------------------------------------------------
  // Idle checker — runs every second, counts idle time
  // -----------------------------------------------------------------------
  _startIdleCheck() {
    if (this._countdownTimer) clearInterval(this._countdownTimer);

    this._countdownTimer = setInterval(() => {
      const elapsed = Date.now() - this._lastActivity;
      this.idleSeconds = Math.floor(elapsed / 1000);

      // Tier 1: Power down models at 900s (15 min)
      if (!this.modelsPoweredDown && elapsed >= MODEL_POWERDOWN_TIMEOUT) {
        this._powerDownModels();
      }

      // Tier 2: Full standby at 1800s (30 min)
      if (!this.isStandby && elapsed >= IDLE_TIMEOUT) {
        this._enterStandby();
      }
    }, 1000);
  },

  // -----------------------------------------------------------------------
  // TIER 1 — POWER DOWN MODELS (1 min idle)
  // Calls Ollama directly at localhost:11434 — no backend dependency
  // -----------------------------------------------------------------------
  _powerDownModels() {
    if (this.modelsPoweredDown) return;
    this.modelsPoweredDown = true;

    // Capture store ref — 'this' may not survive inside async chains
    // with the Alpine proxy, so we use the module-level _powerDown helper.
    _doPowerDown(this);
  },

  // -----------------------------------------------------------------------
  // RELOAD MODELS on wake (if we powered them down)
  // -----------------------------------------------------------------------
  _reloadModels() {
    if (!this.modelsPoweredDown) return;
    this.modelsPoweredDown = false;

    const toReload = [...this._poweredDownModels];
    this._poweredDownModels = [];

    if (toReload.length === 0) return;

    _doReloadModels(toReload);
  },

  // -----------------------------------------------------------------------
  // TIER 2 — ENTER FULL STANDBY (5 min idle)
  // -----------------------------------------------------------------------
  _enterStandby() {
    if (this.isStandby) return;
    this.isStandby = true;

    console.log("[Standby] Entering full standby mode — pausing all resources");

    // Ensure models are powered down too
    if (!this.modelsPoweredDown) {
      this._powerDownModels();
    }

    // 1. Pause all Alpine store refresh timers
    this._pauseStores();

    // 2. Stop the main poll loop
    globalThis._standbyActive = true;

    // 3. Disconnect SocketIO
    try {
      const sock = window._fusionSocket;
      if (sock && typeof sock.disconnect === "function") {
        sock.disconnect();
      }
    } catch (_) { /* ignore */ }

    // 4. Pause splash animation (save CPU)
    globalThis._standbyActive = true;
  },

  // -----------------------------------------------------------------------
  // WAKE — resume everything
  // -----------------------------------------------------------------------
  _wake() {
    if (!this.isStandby) return;
    this.isStandby = false;

    console.log("[Standby] Waking up — resuming all resources");

    // 1. Resume store timers
    this._resumeStores();

    // 2. Resume main poll
    globalThis._standbyActive = false;

    // 3. Reconnect SocketIO
    try {
      const sock = window._fusionSocket;
      if (sock && typeof sock.connect === "function") {
        sock.connect();
      }
    } catch (_) { /* ignore */ }

    // 4. Force an immediate refresh of key stores
    this._immediateRefresh();
  },

  // -----------------------------------------------------------------------
  // Pause all known Alpine stores that have refresh timers
  // -----------------------------------------------------------------------
  _pauseStores() {
    if (typeof Alpine === "undefined") return;

    const storeNames = [
      "commandCenter",
      "providersStore",
      "workflowsStore",
      "blackarchStore",
      "kaliStore",
      "settingsDashStore",
      "messagingStore",
      "voiceStore",
      "tiersStore",
      "promptsStore",
      "evalStore",
      "imageGenStore",
      "batchStore",
      "trainingStore",
      "uiGenStore",
      "agentsStore",
      "toolsStore",
      "deployStore",
      "securityStore",
      "mcpStore",
      "memoryStore",
    ];

    for (const name of storeNames) {
      try {
        const store = Alpine.store(name);
        if (!store) continue;

        // If store has a _refreshTimer, clear it and save the fact
        if (store._refreshTimer) {
          clearInterval(store._refreshTimer);
          _pausedStores.add(name);
        }
      } catch (_) { /* store may not exist */ }
    }
  },

  // -----------------------------------------------------------------------
  // Resume all paused stores
  // -----------------------------------------------------------------------
  _resumeStores() {
    if (typeof Alpine === "undefined") return;

    for (const name of _pausedStores) {
      try {
        const store = Alpine.store(name);
        if (!store) continue;

        // Re-init the store to restart its timer
        if (typeof store.destroy === "function") {
          store._initialized = false;
        }
        if (typeof store.init === "function") {
          store._initialized = false;
          store.init();
        }
      } catch (_) { /* ignore */ }
    }

    _pausedStores.clear();
  },

  // -----------------------------------------------------------------------
  // Force immediate refresh of key stores on wake
  // -----------------------------------------------------------------------
  _immediateRefresh() {
    if (typeof Alpine === "undefined") return;

    const keyStores = ["commandCenter", "providersStore"];
    for (const name of keyStores) {
      try {
        const store = Alpine.store(name);
        if (store && typeof store.refresh === "function") {
          store.refresh();
        }
      } catch (_) { /* ignore */ }
    }
  },

  // -----------------------------------------------------------------------
  // Manual controls
  // -----------------------------------------------------------------------
  forceStandby() {
    this._lastActivity = 0;
    this._powerDownModels();
    this._enterStandby();
  },

  forceWake() {
    this._onActivity();
  },

  forceModelPowerDown() {
    this._powerDownModels();
  },

  get idleDisplay() {
    const s = this.idleSeconds;
    if (s < 60) return s + "s";
    return Math.floor(s / 60) + "m " + (s % 60) + "s";
  },

  /** Countdown to full standby (30 min) */
  get countdownSeconds() {
    const remaining = Math.max(0, 1800 - this.idleSeconds);
    return remaining;
  },

  /** Countdown to model power-down (15 min) */
  get modelCountdownSeconds() {
    if (this.modelsPoweredDown) return 0;
    const remaining = Math.max(0, 900 - this.idleSeconds);
    return remaining;
  },

  /** Human-readable status */
  get powerStatus() {
    if (this.isStandby) return "standby";
    if (this.modelsPoweredDown) return "models-off";
    if (this.idleSeconds > 30) return "idle";
    return "active";
  },
};

export const store = createStore("standby", model);

import * as msgs from "/js/messages.js?v=2";
import * as api from "/js/api.js";
import * as css from "/js/css.js";
import { sleep } from "/js/sleep.js";
import { store as attachmentsStore } from "/components/chat/attachments/attachmentsStore.js";
import { store as speechStore } from "/components/chat/speech/speech-store.js?v=6";
import { store as speechModelStore } from "/components/settings/speech/speech-model-store.js";
import { store as customSpeech } from "/components/custom/speech/custom-speech-store.js?v=6";
import { store as notificationStore } from "/components/notifications/notification-store.js";
import { store as preferencesStore } from "/components/sidebar/bottom/preferences/preferences-store.js?v=7";
import { store as inputStore } from "/components/chat/input/input-store.js";
import { store as chatsStore } from "/components/sidebar/chats/chats-store.js";
import { store as tasksStore } from "/components/sidebar/tasks/tasks-store.js";
import { store as chatTopStore } from "/components/chat/top-section/chat-top-store.js";
import { store as _tooltipsStore } from "/components/tooltips/tooltip-store.js";
import { store as _pageThemeStore } from "/js/page-theme-store.js";

globalThis.fetchApi = api.fetchApi; // TODO - backward compatibility for non-modular scripts, remove once refactored to alpine

// playGrokTTS is defined in index.html (inline script, loads first)
// with single-play protection (_grokTTSBusy + _grokTTSAudio).

// ── AGENT ACTIVITY NARRATION ──
// Speaks brief summaries of what agents are doing during processing.
// DISABLED by default — conflicts with response TTS. Enable via preferences.narration toggle.
let _narrationLastTime = 0;
const _NARRATION_COOLDOWN_MS = 12000; // minimum 12s between narration calls

function _narrateActivity(text) {
  if (!text || !text.trim()) return;
  // Requires EXPLICIT narration preference (separate from speech toggle)
  const narrationOn = window.Alpine?.store("preferences")?.narration === true;
  if (!narrationOn) return;
  // Don't narrate while response TTS is playing
  if (_wasProgressActive) return;
  const now = Date.now();
  if (now - _narrationLastTime < _NARRATION_COOLDOWN_MS) return; // throttle
  _narrationLastTime = now;
  // Limit length for brief announcements
  if (text.length > 120) text = text.substring(0, 120);
  console.log(`%c[Narrate] ${text}`, 'color: #0cf; font-style: italic');
  if (globalThis.playGrokTTS) {
    globalThis.playGrokTTS(text);
  }
}

function _buildNarration(log) {
  const type = log.type;
  const heading = (log.heading || "").trim();
  const kvps = log.kvps || {};

  // Tool calls: announce tool name and target
  if (type === "tool" || type === "code_exe") {
    const toolName = kvps.tool_name || kvps.name || heading || "a tool";
    const target = kvps.path || kvps.file || kvps.filename || kvps.url || "";
    const shortTarget = target ? target.split("/").pop() : "";
    if (toolName.toLowerCase().includes("code_exe") || toolName.toLowerCase().includes("execute")) {
      return `Executing code${shortTarget ? " in " + shortTarget : ""}`;
    }
    if (toolName.toLowerCase().includes("web") || toolName.toLowerCase().includes("search")) {
      return `Searching the web${kvps.query ? " for " + kvps.query.substring(0, 40) : ""}`;
    }
    if (toolName.toLowerCase().includes("browser")) {
      return `Using browser automation`;
    }
    if (toolName.toLowerCase().includes("memory") || toolName.toLowerCase().includes("knowledge")) {
      return `Accessing memory`;
    }
    if (toolName.toLowerCase().includes("write") || toolName.toLowerCase().includes("save")) {
      return `Writing ${shortTarget || "a file"}`;
    }
    if (toolName.toLowerCase().includes("read") || toolName.toLowerCase().includes("file")) {
      return `Reading ${shortTarget || "a file"}`;
    }
    return `Using ${toolName}${shortTarget ? " on " + shortTarget : ""}`;
  }

  // Agent type with tool info: announce agent activity
  if (type === "agent" && (kvps.tool_name || kvps.tool_args)) {
    const toolName = kvps.tool_name || "a tool";
    return `Agent is using ${toolName}`;
  }

  // Delegation
  if (type === "delegation") {
    return `Delegating task to subordinate agent`;
  }

  return null; // nothing to narrate
}
// ── END AGENT ACTIVITY NARRATION ──

// Declare variables for DOM elements, they will be assigned on DOMContentLoaded
let leftPanel,
  rightPanel,
  container,
  chatInput,
  chatHistory,
  sendButton,
  inputSection,
  statusSection,
  progressBar,
  autoScrollSwitch,
  timeDate;

let autoScroll = true;
let context = null;
globalThis.resetCounter = 0; // Used by stores and getChatBasedId
let skipOneSpeech = false;
let socket = null;

// Track progress state for TTS and narration guard
let _wasProgressActive = false;
let _lastResponseContent = "";
let _ttsSpokenForThisTurn = false;

// Sidebar toggle logic is now handled by sidebar-store.js

function initSocket() {
  if (typeof io !== 'undefined') {
    socket = io({
      transports: ['polling', 'websocket'],  // start with polling (always works), upgrade to ws
      upgrade: true,                    // allow upgrade from polling to websocket
      reconnectionDelay: 500,           // reconnect fast on drop
      reconnectionDelayMax: 2000,       // cap reconnect backoff at 2s
      timeout: 5000,                    // connection timeout 5s
      forceNew: false,                  // reuse existing connection
    });
    window._fusionSocket = socket; // expose for standby mode

    socket.on('connect', () => {
      console.log('Socket connected');
      setConnectionStatus(true);
      if (context) {
        socket.emit('join_context', { context_id: context });
      }
    });

    socket.on('disconnect', () => {
      console.log('Socket disconnected');
      setConnectionStatus(false);
    });

    socket.on('connect_error', (err) => {
      console.error('[WS] connect_error:', err.message);
    });

    socket.on('genui_update', (data) => {
      console.log('[WS] genui_update received');
      try {
        const genUiStore = globalThis.Alpine?.store('genUiStore');
        if (genUiStore && data.dashboard) {
          genUiStore.setDashboard(data.dashboard);
        }
        // Also dispatch DOM event for non-Alpine listeners
        document.dispatchEvent(new CustomEvent('genui-dashboard-update', { detail: data.dashboard }));
      } catch (_e) { /* genui store not loaded yet */ }
    });

    socket.on('model_change', (data) => {
      console.log('[WS] model_change:', data.changes, 'reason:', data.reason);
      document.dispatchEvent(new CustomEvent('model-auto-changed', { detail: data }));
      document.dispatchEvent(new Event('settings-updated'));
    });

    // Hot-patch: reload CSS and optionally execute JS without full page refresh
    socket.on('hot_patch', (data) => {
      console.log('[HOT_PATCH] Received hot patch signal');
      // Reload all CSS by cache-busting link tags
      if (data.css !== false) {
        document.querySelectorAll('link[rel="stylesheet"]').forEach(link => {
          const href = link.getAttribute("href");
          if (href) {
            const url = new URL(href, window.location);
            url.searchParams.set("_hp", Date.now());
            link.setAttribute("href", url.toString());
          }
        });
        console.log('[HOT_PATCH] CSS reloaded');
      }
      // Execute arbitrary JS if provided (for re-rendering existing content)
      if (data.js) {
        try { new Function(data.js)(); } catch (e) { console.error('[HOT_PATCH] JS error:', e); }
      }
    });

    socket.on('log_update', (data) => {
      if (data.context === context) {
        const log = data.log;
        const messageId = log.id || log.no;
        console.debug('[WS] log_update:', log.type, messageId, log.heading?.substring(0,30));
        setMessage(
          messageId,
          log.type,
          log.heading,
          log.content,
          log.temp,
          log.kvps,
          log.timestamp,
          log.duration_ms,
          log.agent_number || 0
        );

        // Feed live preview panel
        try {
          const lpStore = globalThis.Alpine?.store('livePreview');
          if (lpStore) {
            lpStore.feedMessage(log.type, log.heading, log.content, log.kvps);
            // End stream when response is finished
            if (log.type === 'response' && log.kvps?.finished === true) {
              lpStore.endStream();
            }
            // Clear preview on new user message
            if (log.type === 'user') {
              lpStore.clear();
            }
          }
        } catch (_e) { /* live preview store not loaded yet */ }

        // Feed model metrics to performance dashboard store
        if (data.model_metrics) {
          try {
            const perfStore = globalThis.Alpine?.store('modelPerformance');
            if (perfStore && perfStore.addResponseMetric) {
              perfStore.addResponseMetric(data.model_metrics);
            }
          } catch (_e) { /* store not loaded yet */ }
        }

        // Track response content as it streams in
        if (log.type === "response" && log.content) {
          _lastResponseContent = log.content;
        }
        if (log.type === "user") {
          _lastResponseContent = "";
          _ttsSpokenForThisTurn = false;
        }

        // Detect agent finishing: progress_active goes true → false
        const nowActive = !!data.progress_active;
        if (_wasProgressActive && !nowActive && _lastResponseContent && !_ttsSpokenForThisTurn) {
          const speechOn = window.Alpine?.store("preferences")?.speech !== false;
          if (speechOn && globalThis.playGrokTTS) {
            _ttsSpokenForThisTurn = true; // prevent re-firing
            const textToSpeak = _lastResponseContent;
            _lastResponseContent = "";
            globalThis.playGrokTTS(textToSpeak);
          }
        }
        _wasProgressActive = nowActive;

        updateProgress(data.progress, data.progress_active);

        // Narrate agent activity (tool calls, delegation, etc.)
        try {
          const narration = _buildNarration(log);
          if (narration) _narrateActivity(narration);
        } catch (_e) { /* narration is non-critical */ }
      }
    });
  } else {
    console.warn("Socket.io client library not loaded.");
  }
}

export async function sendMessage() {
  const chatInputEl = document.getElementById("chat-input");
  if (!chatInputEl) {
    console.warn("chatInput not available, cannot send message");
    return;
  }
  try {
    const message = chatInputEl.value.trim();
    const attachmentsWithUrls = attachmentsStore.getAttachmentsForSending();
    const hasAttachments = attachmentsWithUrls.length > 0;

    if (message || hasAttachments) {
      // Ensure we're on the chat page when sending a message
      const dashNav = globalThis.Alpine?.store("dashboardNav");
      if (dashNav && dashNav.activePage !== "chat") {
        dashNav.activePage = "chat";
        localStorage.setItem("dashboardActivePage", "chat");
      }

      let response;
      const messageId = generateGUID();

      // Save message text before clearing (for restore on failure)
      const savedMessage = message;

      // Clear input and attachments
      chatInputEl.value = "";
      attachmentsStore.clearAttachments();
      adjustTextareaHeight();

      // Always render user message optimistically before API call
      setMessage(messageId, "user", hasAttachments ? "Uploading attachments..." : "THE CREATOR", message, false, {});

      // Include attachments in the user message
      if (hasAttachments) {
        const formData = new FormData();
        formData.append("text", message);
        formData.append("context", context);
        formData.append("message_id", messageId);

        for (let i = 0; i < attachmentsWithUrls.length; i++) {
          formData.append("attachments", attachmentsWithUrls[i].file);
        }

        response = await api.fetchApi("/message_async", {
          method: "POST",
          body: formData,
        });
      } else {
        // For text-only messages
        const data = {
          text: message,
          context,
          message_id: messageId,
        };
        response = await api.fetchApi("/message_async", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify(data),
        });
      }

      // Handle response
      if (!response.ok) {
        // Restore message text so user can retry
        chatInputEl.value = savedMessage;
        adjustTextareaHeight();
        const errText = await response.text().catch(() => `HTTP ${response.status}`);
        throw new Error(`Server returned ${response.status}: ${errText.substring(0, 120)}`);
      }
      const jsonResponse = await response.json();
      console.debug('[SEND] response:', jsonResponse);
      if (!jsonResponse) {
        toast("No response returned.", "error");
      } else {
        console.debug('[SEND] calling setContext with:', jsonResponse.context);
        setContext(jsonResponse.context);
      }
    }
  } catch (e) {
    console.error('[SEND] ERROR in sendMessage:', e);
    toastFetchError("Error sending message", e); // Will use new notification system
  }
}
globalThis.sendMessage = sendMessage;

export function toastFetchError(text, error) {
  console.error(text, error);
  // Use new frontend error notification system (async, but we don't need to wait)
  const errorMessage = error?.message || error?.toString() || "Unknown error";

  if (getConnectionStatus()) {
    // Backend is connected, just show the error
    toastFrontendError(`${text}: ${errorMessage}`).catch((e) =>
      console.error("Failed to show error toast:", e)
    );
  } else {
    // Backend is disconnected, show connection error
    toastFrontendError(
      `${text} (backend appears to be disconnected): ${errorMessage}`,
      "Connection Error"
    ).catch((e) => console.error("Failed to show connection error toast:", e));
  }
}
globalThis.toastFetchError = toastFetchError;

// Event listeners will be set up in DOMContentLoaded

export function updateChatInput(text) {
  const chatInputEl = document.getElementById("chat-input");
  if (!chatInputEl) {
    console.warn("`chatInput` element not found, cannot update.");
    return;
  }
  console.log("updateChatInput called with:", text);

  // Append text with proper spacing
  const currentValue = chatInputEl.value;
  const needsSpace = currentValue.length > 0 && !currentValue.endsWith(" ");
  chatInputEl.value = currentValue + (needsSpace ? " " : "") + text + " ";

  // Adjust height and trigger input event
  adjustTextareaHeight();
  chatInputEl.dispatchEvent(new Event("input"));

  console.log("Updated chat input value:", chatInputEl.value);
}

async function updateUserTime() {
  let userTimeElement = document.getElementById("time-date");

  while (!userTimeElement) {
    await sleep(100);
    userTimeElement = document.getElementById("time-date");
  }

  const now = new Date();
  const hours = now.getHours();
  const minutes = now.getMinutes();
  const seconds = now.getSeconds();
  const ampm = hours >= 12 ? "pm" : "am";
  const formattedHours = hours % 12 || 12;

  // Format the time
  const timeString = `${formattedHours}:${minutes
    .toString()
    .padStart(2, "0")}:${seconds.toString().padStart(2, "0")} ${ampm}`;

  // Format the date
  const options = { year: "numeric", month: "short", day: "numeric" };
  const dateString = now.toLocaleDateString(undefined, options);

  // Update the HTML
  userTimeElement.innerHTML = `${timeString}<br><span id="user-date">${dateString}</span>`;
}

updateUserTime();
setInterval(updateUserTime, 1000);

// Debounced smooth auto-scroll — coalesces rapid scroll requests into one per frame
let _scrollRafId = null;
let _programmaticScroll = false; // flag to ignore scroll events from our own scrolling
function _smoothAutoScroll(el) {
  if (_scrollRafId) return; // already scheduled
  _scrollRafId = requestAnimationFrame(() => {
    _scrollRafId = null;
    _programmaticScroll = true;
    el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
    // Clear flag after scroll settles
    setTimeout(() => { _programmaticScroll = false; }, 300);
  });
}

function setMessage(id, type, heading, content, temp, kvps = null, timestamp = null, durationMs = null, /* tokensIn = 0, tokensOut = 0, */ agentNumber = 0) {
  const result = msgs.setMessage(id, type, heading, content, temp, kvps, timestamp, durationMs, /* tokensIn, tokensOut, */ agentNumber);
  const chatHistoryEl = document.getElementById("chat-history");
  // Always scroll during active streaming, or when autoScroll is on
  if (chatHistoryEl && (preferencesStore.autoScroll || _wasProgressActive)) {
    _smoothAutoScroll(chatHistoryEl);
  }
  return result;
}

globalThis.loadKnowledge = async function () {
  await inputStore.loadKnowledge();
};

function adjustTextareaHeight() {
  const chatInputEl = document.getElementById("chat-input");
  if (chatInputEl) {
    chatInputEl.style.height = "auto";
    chatInputEl.style.height = chatInputEl.scrollHeight + "px";
  }
}

export const sendJsonData = async function (url, data) {
  return await api.callJsonApi(url, data);
  // const response = await api.fetchApi(url, {
  //     method: 'POST',
  //     headers: {
  //         'Content-Type': 'application/json'
  //     },
  //     body: JSON.stringify(data)
  // });

  // if (!response.ok) {
  //     const error = await response.text();
  //     throw new Error(error);
  // }
  // const jsonResponse = await response.json();
  // return jsonResponse;
};
globalThis.sendJsonData = sendJsonData;

function generateGUID() {
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, function (c) {
    var r = (Math.random() * 16) | 0;
    var v = c === "x" ? r : (r & 0x3) | 0x8;
    return v.toString(16);
  });
}

export function getConnectionStatus() {
  return chatTopStore.connected;
}
globalThis.getConnectionStatus = getConnectionStatus;

function setConnectionStatus(connected) {
  chatTopStore.connected = connected;
  // connectionStatus = connected;
  // // Broadcast connection status without touching Alpine directly
  // try {
  //   window.dispatchEvent(
  //     new CustomEvent("connection-status", { detail: { connected } })
  //   );
  // } catch (_e) {
  //   // no-op
  // }
}

let lastLogVersion = 0;
let lastLogGuid = "";
let lastSpokenNo = 0;

export async function poll() {
  let updated = false;
  try {
    // Get timezone from navigator
    const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;

    const log_from = lastLogVersion;
    console.debug('[POLL] ctx=', context, 'log_from=', log_from);
    const response = await sendJsonData("/poll", {
      log_from: log_from,
      notifications_from: notificationStore.lastNotificationVersion || 0,
      context: context || null,
      timezone: timezone,
    });

    // Check if the response is valid
    if (!response) {
      console.error("Invalid response from poll endpoint");
      return false;
    }

    // deselect chat if it is requested by the backend
    if (response.deselect_chat) {
      chatsStore.deselectChat();
      return;
    }

    // Check for API key request
    if (response.api_key_required) {
      console.log("API Key required for:", response.api_key_required);
      if (window.requestApiKey) {
        window.requestApiKey(response.api_key_required).then(result => {
           if (result.action === 'skip') {
             // User skipped, maybe trigger fallback manually?
             // For now just log it
             console.log("User skipped API key entry");
           }
        });
      }
    }

    if (
      response.context != context &&
      !(response.context === null && context === null) &&
      context !== null
    ) {
      console.debug('[POLL] context mismatch, dropping. resp.ctx=', response.context, 'local ctx=', context);
      return;
    }

    // if the chat has been reset, restart this poll as it may have been called with incorrect log_from
    if (lastLogGuid != response.log_guid) {
      console.debug('[POLL] guid mismatch, clearing and re-polling. old=', lastLogGuid, 'new=', response.log_guid);
      const chatHistoryEl = document.getElementById("chat-history");
      if (chatHistoryEl) chatHistoryEl.innerHTML = "";
      msgs.resetProcessGroups(); // Reset process groups on chat reset
      lastLogVersion = 0;
      lastLogGuid = response.log_guid;
      await poll();
      return;
    }

    if (lastLogVersion != response.log_version) {
      updated = true;
      console.debug('[POLL] processing', response.logs.length, 'logs, version', lastLogVersion, '->', response.log_version);
      for (const log of response.logs) {
        const messageId = log.id || log.no; // Use log.id if available
        setMessage(
          messageId,
          log.type,
          log.heading,
          log.content,
          log.temp,
          log.kvps,
          log.timestamp,
          log.duration_ms,
          // log.tokens_in,
          // log.tokens_out,
          log.agent_number || 0  // Agent number for identifying main/subordinate agents
        );
      }
      afterMessagesUpdate(response.logs);
    }

    lastLogVersion = response.log_version;
    lastLogGuid = response.log_guid;

    updateProgress(response.log_progress, response.log_progress_active);

    // Update notifications from response
    notificationStore.updateFromPoll(response);

    //set ui model vars from backend
    inputStore.paused = response.paused;

    // Update status icon state
    setConnectionStatus(true);

    // Update chats list using store
    let contexts = response.contexts || [];
    chatsStore.applyContexts(contexts);

    // Update tasks list using store
    let tasks = response.tasks || [];
    tasksStore.applyTasks(tasks);

    // Make sure the active context is properly selected in both lists
    if (context) {
      // Update selection in both stores
      chatsStore.setSelected(context);

      const contextInChats = chatsStore.contains(context);
      const contextInTasks = tasksStore.contains(context);

      if (contextInTasks) {
        tasksStore.setSelected(context);
      }

      if (!contextInChats && !contextInTasks) {
        if (chatsStore.contexts.length > 0) {
          // If it doesn't exist in the list but other contexts do, fall back to the first
          const firstChatId = chatsStore.firstId();
          if (firstChatId) {
            setContext(firstChatId);
            chatsStore.setSelected(firstChatId);
          }
        } else if (typeof deselectChat === "function") {
          // No contexts remain – clear state so the welcome screen can surface
          deselectChat();
        }
      }
    } else {
      const welcomeStore =
        globalThis.Alpine && typeof globalThis.Alpine.store === "function"
          ? globalThis.Alpine.store("welcomeStore")
          : null;
      const welcomeVisible = Boolean(welcomeStore && welcomeStore.isVisible);

      // No context selected, try to select the first available item unless welcome screen is active
      if (!welcomeVisible && contexts.length > 0) {
        const firstChatId = chatsStore.firstId();
        if (firstChatId) {
          setContext(firstChatId);
          chatsStore.setSelected(firstChatId);
        }
      }
    }

    lastLogVersion = response.log_version;
    lastLogGuid = response.log_guid;
  } catch (error) {
    setConnectionStatus(false);
    throw error; // Let _doPoll handle logging with backoff
  }

  return updated;
}
globalThis.poll = poll;

function afterMessagesUpdate(logs) {
  // Only speak from poll if socket is NOT available at all
  // to avoid double-speaking (socket event + poll)
  if (typeof io !== 'undefined' && socket) return;

  if (speechModelStore.tts_enabled) {
    speakMessages(logs);
  }
}

function speakMessages(logs) {
  if (skipOneSpeech) {
    skipOneSpeech = false;
    return;
  }
  
  // Auto-play when speech preference is ON, or when mic was used
  const speechPrefOn = window.Alpine?.store("preferences")?.speech === true;
  const shouldAutoPlay = speechPrefOn || speechModelStore.shouldAutoPlay?.() ||
                         (speechModelStore.tts_enabled && speechModelStore.mic_was_used);

  console.log(`[TTS] speakMessages called, shouldAutoPlay: ${shouldAutoPlay}, speechPref: ${speechPrefOn}, micWasUsed: ${speechModelStore.mic_was_used}, tts_enabled: ${speechModelStore.tts_enabled}`);
  
  // log.no, log.type, log.heading, log.content
  for (let i = logs.length - 1; i >= 0; i--) {
    const log = logs[i];

    // finished response
    if (log.type == "response" && log.kvps?.finished) {
      
      // Only auto-play TTS if mic was used for this interaction
      if (!shouldAutoPlay) {
        console.log("[TTS] Skipping auto-play (mic not used)");
        return;
      }
      
      console.log("[TTS] Auto-playing response via global GrokTTS...");

      // Use GLOBAL playGrokTTS — proven working, bypasses all stores
      globalThis.playGrokTTS(log.content);
      
      // Clear mic flag after playing
      if (speechModelStore.mic_was_used) {
        console.log("[TTS] Cleared mic used flag");
        speechModelStore.clearMicUsed();
      }
      return;

      // finished LLM headline, not response
    } else if (
      log.type == "agent" &&
      log.kvps &&
      log.kvps.headline &&
      log.kvps.tool_args &&
      log.kvps.tool_name != "response"
    ) {
      // lastSpokenNo = log.no;
      globalThis.playGrokTTS(log.kvps.headline);
      return;
    }
  }
}

function updateProgress(progress, active) {
  const progressBarEl = document.getElementById("progress-bar");
  const loadingBarContainer = document.getElementById("loading-bar-container"); // Select new container

  if (!progressBarEl) return;
  if (!progress) progress = "";
  
  if (!active) {
    removeClassFromElement(progressBarEl, "shiny-text");
    if (loadingBarContainer) removeClassFromElement(loadingBarContainer, "active"); // Hide bar
  } else {
    addClassToElement(progressBarEl, "shiny-text");
    if (loadingBarContainer) addClassToElement(loadingBarContainer, "active"); // Show bar
  }

  progress = msgs.convertIcons(progress);

  if (progressBarEl.innerHTML != progress) {
    progressBarEl.innerHTML = progress;
  }
}

globalThis.pauseAgent = async function (paused) {
  await inputStore.pauseAgent(paused);
};

function generateShortId() {
  const chars =
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";
  let result = "";
  for (let i = 0; i < 8; i++) {
    result += chars.charAt(Math.floor(Math.random() * chars.length));
  }
  return result;
}

export const newContext = function () {
  context = generateShortId();
  setContext(context);
};
globalThis.newContext = newContext;

export const setContext = function (id) {
  console.debug('[CTX] setContext called:', id, 'current:', context);
  if (id == context) return;

  if (socket && context) {
    socket.emit('leave_context', { context_id: context });
  }

  context = id;

  // Immediately update welcome visibility and dashboard nav when context changes
  if (id) {
    const ws = globalThis.Alpine?.store("welcomeStore");
    if (ws) ws.isVisible = false;
    const dn = globalThis.Alpine?.store("dashboardNav");
    if (dn && dn.activePage !== "chat") {
      dn.activePage = "chat";
      localStorage.setItem("dashboardActivePage", "chat");
    }
  }

  if (socket && context) {
    socket.emit('join_context', { context_id: context });
  }

  // Always reset the log tracking variables when switching contexts
  // This ensures we get fresh data from the backend
  lastLogGuid = "";
  lastLogVersion = 0;
  lastSpokenNo = 0;

  // Stop speech when switching chats
  speechStore.stopAudio();

  // Reset process groups for new context
  msgs.resetProcessGroups();

  // Clear the chat history immediately to avoid showing stale content
  const chatHistoryEl = document.getElementById("chat-history");
  if (chatHistoryEl) chatHistoryEl.innerHTML = "";

  // Update both selected states using stores
  chatsStore.setSelected(id);
  tasksStore.setSelected(id);

  //skip one speech if enabled when switching context
  if (localStorage.getItem("speech") == "true") skipOneSpeech = true;
};

export const deselectChat = function () {
  // Switch back to chat view if on a dashboard page
  const dashNav = globalThis.Alpine?.store("dashboardNav");
  if (dashNav && dashNav.activePage !== "chat") {
    dashNav.activePage = "chat";
    localStorage.setItem("dashboardActivePage", "chat");
  }

  // Clear current context to show welcome screen
  setContext(null);

  // Clear localStorage selections so we don't auto-restore
  localStorage.removeItem("lastSelectedChat");
  localStorage.removeItem("lastSelectedTask");

  // Clear the chat history
  chatHistory.innerHTML = "";
};
globalThis.deselectChat = deselectChat;

export const getContext = function () {
  return context;
};
globalThis.getContext = getContext;
globalThis.setContext = setContext;

export const getChatBasedId = function (id) {
  return context + "-" + globalThis.resetCounter + "-" + id;
};

function addClassToElement(element, className) {
  element.classList.add(className);
}

function removeClassFromElement(element, className) {
  element.classList.remove(className);
}

export function justToast(text, type = "info", timeout = 5000, group = "") {
  notificationStore.addFrontendToastOnly(type, text, "", timeout / 1000, group);
}
globalThis.justToast = justToast;

export function toast(text, type = "info", timeout = 5000) {
  // Convert timeout from milliseconds to seconds for new notification system
  const display_time = Math.max(timeout / 1000, 1); // Minimum 1 second

  // Use new frontend notification system based on type
  switch (type.toLowerCase()) {
    case "error":
      return notificationStore.frontendError(text, "Error", display_time);
    case "success":
      return notificationStore.frontendInfo(text, "Success", display_time);
    case "warning":
      return notificationStore.frontendWarning(text, "Warning", display_time);
    case "info":
    default:
      return notificationStore.frontendInfo(text, "Info", display_time);
  }
}
globalThis.toast = toast;

// OLD: hideToast function removed - now using new notification system

function scrollChanged(isAtBottom) {
  // Reflect scroll state into preferences store; UI is bound via x-model
  preferencesStore.autoScroll = isAtBottom;
}

export function updateAfterScroll() {
  // Skip scroll detection during our own programmatic scrolling
  if (_programmaticScroll) return;

  const tolerancePx = 10;
  const chatHistory = document.getElementById("chat-history");
  if (!chatHistory) return;

  const isAtBottom =
    chatHistory.scrollHeight - chatHistory.scrollTop <=
    chatHistory.clientHeight + tolerancePx;

  scrollChanged(isAtBottom);
}
globalThis.updateAfterScroll = updateAfterScroll;

// setInterval(poll, 250);

let isPolling = false;

async function startPolling() {
  const shortInterval = 25;
  const longInterval = 250;
  const shortIntervalPeriod = 100;
  let shortIntervalCount = 0;
  let consecutiveErrors = 0;

  async function _doPoll() {
    // Standby mode — skip polling to save resources
    if (globalThis._standbyActive) {
      setTimeout(_doPoll.bind(this), 1000); // check again in 1s
      return;
    }
    if (isPolling) return; // Prevent overlapping polls
    isPolling = true;

    let nextInterval = longInterval;

    try {
      const result = await poll();
      consecutiveErrors = 0; // Reset on success
      if (result) shortIntervalCount = shortIntervalPeriod;
      if (shortIntervalCount > 0) shortIntervalCount--;
      nextInterval = shortIntervalCount > 0 ? shortInterval : longInterval;
    } catch (error) {
      consecutiveErrors++;
      // Exponential backoff: 1s, 2s, 4s, 8s... capped at 15s
      nextInterval = Math.min(1000 * Math.pow(2, consecutiveErrors - 1), 15000);
      if (consecutiveErrors <= 3) {
        console.error("Poll error (retry in " + nextInterval + "ms):", error);
      } else if (consecutiveErrors === 4) {
        console.error("Server unreachable — backing off (suppressing further errors)");
      }
      // else: suppress further console spam
    } finally {
      isPolling = false;
    }

    // Call the function again after the selected interval
    setTimeout(_doPoll.bind(this), nextInterval);
  }

  _doPoll();
}

// All initializations and event listeners are now consolidated here
document.addEventListener("DOMContentLoaded", function () {
  // Assign DOM elements to variables now that the DOM is ready
  leftPanel = document.getElementById("left-panel");
  rightPanel = document.getElementById("right-panel");
  container = document.querySelector(".container");
  chatInput = document.getElementById("chat-input");
  chatHistory = document.getElementById("chat-history");
  sendButton = document.getElementById("send-button");
  inputSection = document.getElementById("input-section");
  statusSection = document.getElementById("status-section");
  progressBar = document.getElementById("progress-bar");
  autoScrollSwitch = document.getElementById("auto-scroll-switch");
  timeDate = document.getElementById("time-date-container");

  // Sidebar and input event listeners are now handled by their respective stores

  if (chatHistory) {
    chatHistory.addEventListener("scroll", updateAfterScroll);
  }

  // Initialize WebSocket
  initSocket();

  // Start polling for updates
  startPolling();
});

/*
 * Fusion Swarms Chat UI
 *
 * Unified sidebar layout:
 * - Both Chats and Tasks lists are always visible in a vertical layout
 * - Both lists are sorted by creation time (newest first)
 * - Tasks use the same context system as chats for communication with the backend
 */

// Global Logo Animation — now handled by <video> elements (zero server requests).
// The old setInterval img.src loop has been removed because it flooded
// Flask's single-threaded werkzeug with ~24 req/s per animated element,
// blocking all other requests and crashing the server.
// All logo animations now use: <video autoplay muted loop playsinline src="/Video/Logo/logo-animation.webm">

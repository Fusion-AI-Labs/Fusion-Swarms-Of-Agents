import { createStore } from "/js/AlpineStore.js";
import { updateChatInput, sendMessage, sendJsonData } from "/index.js";
import { sleep } from "/js/sleep.js";
import { store as microphoneSettingStore } from "/components/settings/speech/microphone-setting-store.js";
import { store as speechModelStore } from "/components/settings/speech/speech-model-store.js";
import * as shortcuts from "/js/shortcuts.js";

const Status = {
  INACTIVE: "inactive",
  ACTIVATING: "activating",
  LISTENING: "listening",
  RECORDING: "recording",
  WAITING: "waiting",
  PROCESSING: "processing",
};

// Create the speech store
const model = {
  // Initialization guard
  _initialized: false,

  // STT Settings
  stt_model_size: "tiny",
  stt_language: "en",
  stt_silence_threshold: 0.03,  // RMS threshold for voice detection (0.0 to 1.0)
  stt_silence_duration: 400,  // Detect silence after 400ms (faster)
  stt_waiting_timeout: 200,  // Process immediately after silence (200ms)

  // TTS Settings
  tts_kokoro: true,  // Default to Kokoro since browser TTS requires speech-dispatcher

  // TTS State
  isSpeaking: false,
  speakingId: "",
  speakingText: "",
  currentAudio: null,
  audioEl: null,
  audioContext: null,
  userHasInteracted: false,
  stopSpeechChain: false,
  ttsStream: null,
  _kokoroFailed: false,   // cache Kokoro failure to avoid repeated retries
  _browserFailed: false,  // cache browser TTS failure to avoid repeated retries

  // STT State
  microphoneInput: null,
  isProcessingClick: false,
  selectedDevice: null,

  // Getter for micStatus - delegates to microphoneInput
  get micStatus() {
    return this.microphoneInput?.status || Status.INACTIVE;
  },

  updateMicrophoneButtonUI() {
    const microphoneButton = document.getElementById("microphone-button");
    if (!microphoneButton) return;
    const status = this.micStatus;
    microphoneButton.classList.remove(
      "mic-inactive",
      "mic-activating",
      "mic-listening",
      "mic-recording",
      "mic-waiting",
      "mic-processing"
    );
    microphoneButton.classList.add(`mic-${status.toLowerCase()}`);
    microphoneButton.setAttribute("data-status", status);
  },

  async handleMicrophoneClick() {
    console.log("[Mic] Microphone button clicked, status:", this.micStatus);
    if (this.isProcessingClick) {
      console.log("[Mic] Already processing click, ignoring");
      return;
    }
    this.isProcessingClick = true;
    
    // Mark mic as used for auto-TTS IMMEDIATELY (before any async operations)
    // This ensures voice interactions always trigger auto-TTS
    speechModelStore.markMicUsed();
    console.log("[Mic] Marked as used for auto-TTS");
    
    try {
      // reset mic input if device has changed in settings
      const device = microphoneSettingStore.getSelectedDevice();
      if (device != this.selectedDevice) {
        this.selectedDevice = device;
        this.microphoneInput = null;
        console.log("[Mic] Device changed, microphoneInput reset");
      }

      if (!this.microphoneInput) {
        console.log("[Mic] Initializing microphone...");
        const initialized = await this.initMicrophone();
        console.log("[Mic] Initialization result:", initialized ? "success" : "failed");
        if (!initialized) {
          console.error("[Mic] Failed to initialize microphone");
          return;
        }
      }

      if (this.microphoneInput) {
        console.log("[Mic] Toggling microphone...");
        await this.microphoneInput.toggle();
        console.log("[Mic] Toggle complete, status:", this.micStatus);
      } else {
        console.error("[Mic] Microphone not available after init");
      }
    } catch (e) {
      console.error("[Mic] Error in handleMicrophoneClick:", e);
    } finally {
      // Longer debounce to prevent double-clicking
      setTimeout(() => {
        this.isProcessingClick = false;
      }, 500);
    }
  },

  // Initialize speech functionality
  async init() {
    // Guard against multiple initializations
    if (this._initialized) {
      console.log(
        "[Speech Store] Already initialized, skipping duplicate init()"
      );
      return;
    }

    this._initialized = true;
    await this.loadSettings();
    this.setupBrowserTTS();
    this.setupUserInteractionHandling();
  },

  // Load settings from server
  async loadSettings() {
    try {
      const response = await fetchApi("/settings_get", { method: "POST" });
      const data = await response.json();
      const settings = data?.settings || {};

      if (settings) {
        this.stt_model_size = settings.stt_model_size ?? this.stt_model_size;
        this.stt_language = settings.stt_language ?? this.stt_language;
        this.stt_silence_threshold =
          settings.stt_silence_threshold ?? this.stt_silence_threshold;
        this.stt_silence_duration =
          settings.stt_silence_duration ?? this.stt_silence_duration;
        this.stt_waiting_timeout =
          settings.stt_waiting_timeout ?? this.stt_waiting_timeout;
        this.tts_kokoro = settings.tts_kokoro ?? this.tts_kokoro;
      }
    } catch (error) {
      window.toastFetchError("Failed to load speech settings", error);
      console.error("Failed to load speech settings:", error);
    }
  },

  // Setup browser TTS
  setupBrowserTTS() {
    this.synth = window.speechSynthesis;
    this.browserUtterance = null;
  },

  // Setup user interaction handling for autoplay policy
  setupUserInteractionHandling() {
    const enableAudio = () => {
      if (!this.userHasInteracted) {
        this.userHasInteracted = true;
        this._audioPromptShown = false;
        console.log("User interaction detected - audio playback enabled");

        // Create a dummy audio context to "unlock" audio
        try {
          this.audioContext = new (window.AudioContext ||
            window.webkitAudioContext)();
          this.audioContext.resume();
        } catch (e) {
          console.log("AudioContext not available");
        }
      }
    };

    // Listen for any user interaction
    const events = ["click", "touchstart", "keydown", "mousedown"];
    events.forEach((event) => {
      document.addEventListener(event, enableAudio, {
        once: true,
        passive: true,
      });
    });
  },

  // main speak function, allows to speak a stream of text that is generated piece by piece
  async speakStream(id, text, finished = false) {
    console.log(`[TTS] speakStream called: id=${id}, text="${text?.substring(0, 50)}...", finished=${finished}`);
    
    // Auto-enable user interaction flag if speech is enabled (for autoplay after first interaction)
    if (Alpine.store('preferences')?.speech && !this.userHasInteracted) {
      console.log("[TTS] Auto-setting userHasInteracted because speech is enabled");
      this.userHasInteracted = true;
    }
    
    // if already running the same stream, do nothing
    if (
      this.ttsStream &&
      this.ttsStream.id === id &&
      this.ttsStream.text === text &&
      this.ttsStream.finished === finished
    ) {
      console.log("[TTS] Same stream already running, skipping");
      return;
    }

    // if user has not interacted (after reload), do not play audio
    if (!this.userHasInteracted) return this.showAudioPermissionPrompt();

    // new stream
    if (!this.ttsStream || this.ttsStream.id !== id) {
      // this.stop(); // stop potential previous stream
      // create new stream data
      this.ttsStream = {
        id,
        text,
        finished,
        running: false,
        lastChunkIndex: -1,
        stopped: false,
        chunks: [],
      };
    } else {
      // update existing stream data
      this.ttsStream.finished = finished;
      this.ttsStream.text = text;
    }

    // cleanup text
    const cleanText = this.cleanText(text);
    if (!cleanText.trim()) return;

    // chunk it for faster processing
    this.ttsStream.chunks = this.chunkText(cleanText);
    if (this.ttsStream.chunks.length == 0) return;

    // if stream was already running, just updating chunks is enough
    if (this.ttsStream.running) return;
    else this.ttsStream.running = true; // proceed to running phase

    // terminator function to kill the stream if new stream has started
    const terminator = () =>
      this.ttsStream?.id !== id || this.ttsStream?.stopped;

    const spoken = [];

    // loop chunks from last spoken chunk index
    for (
      let i = this.ttsStream.lastChunkIndex + 1;
      i < this.ttsStream.chunks.length;
      i++
    ) {
      // do not speak the last chunk until finished (it is being generated)
      if (i == this.ttsStream.chunks.length - 1 && !this.ttsStream.finished)
        break;

      // set the index of last spoken chunk
      this.ttsStream.lastChunkIndex = i;

      // speak the chunk
      spoken.push(this.ttsStream.chunks[i]);
      await this._speak(this.ttsStream.chunks[i], i > 0, () => terminator());
    }

    // at the end, finish stream data
    this.ttsStream.running = false;
  },

  // simplified speak function, speak a single finished piece of text
  async speak(text) {
    const id = Math.random();
    return await this.speakStream(id, text, true);
  },

  // Provider failure caches
  _xaiFailed: false,
  _rivaFailed: false,

  // speak wrapper — tries NVIDIA Riva → xAI Grok → Kokoro → Browser TTS (with caching)
  async _speak(text, waitForPrevious, terminator) {
    console.log(`%c[TTS] _speak: "${text.substring(0, 40)}..." kokoro=${this.tts_kokoro} kokoroFail=${this._kokoroFailed} xaiFail=${this._xaiFailed} rivaFail=${this._rivaFailed} browserFail=${this._browserFailed}`, 'color: #0af');

    const tryKokoro = async () => {
      if (this._kokoroFailed) throw new Error("Kokoro cached fail");
      try {
        console.log("%c[TTS] Trying Kokoro...", "color: #0f0");
        await this.speakWithKokoro(text, waitForPrevious, terminator);
        console.log("%c[TTS] Kokoro SUCCESS", "color: #0f0; font-weight: bold");
      } catch (error) {
        this._kokoroFailed = true;
        setTimeout(() => { this._kokoroFailed = false; }, 30000);
        console.warn("[TTS] Kokoro FAILED:", error.message);
        throw error;
      }
    };

    const tryXai = async () => {
      if (this._xaiFailed) {
        console.log("%c[TTS] xAI cache expired, retrying...", "color: #f80");
        this._xaiFailed = false; // Always retry Grok — it's our primary
      }
      try {
        console.log("%c[TTS] >>> GROK TTS SPEAKING <<<", "color: #f80; font-size: 14px; font-weight: bold");
        await this.speakWithProvider("xai", text, "Ara", waitForPrevious, terminator);
        console.log("%c[TTS] >>> GROK SUCCESS <<<", "color: #0f0; font-size: 14px; font-weight: bold");
      } catch (error) {
        this._xaiFailed = true;
        setTimeout(() => { this._xaiFailed = false; }, 10000); // retry after 10s
        console.error("%c[TTS] GROK FAILED:", "color: red; font-weight: bold", error.message);
        throw error;
      }
    };

    const tryRiva = async () => {
      if (this._rivaFailed) throw new Error("Riva cached fail");
      try {
        console.log("%c[TTS] Trying NVIDIA Riva...", "color: #76b900; font-weight: bold");
        await this.speakWithProvider("nvidia_riva", text, "English-US-Female-1", waitForPrevious, terminator);
        console.log("%c[TTS] NVIDIA Riva SUCCESS", "color: #76b900; font-weight: bold");
      } catch (error) {
        this._rivaFailed = true;
        setTimeout(() => { this._rivaFailed = false; }, 60000);
        console.warn("[TTS] NVIDIA Riva FAILED:", error.message);
        throw error;
      }
    };

    const tryBrowser = async () => {
      if (this._browserFailed) throw new Error("Browser cached fail");
      try {
        console.log("%c[TTS] Trying Browser TTS...", "color: #ff0");
        await this.speakWithBrowser(text, waitForPrevious, terminator);
        console.log("%c[TTS] Browser SUCCESS", "color: #ff0; font-weight: bold");
      } catch (error) {
        this._browserFailed = true;
        setTimeout(() => { this._browserFailed = false; }, 60000);
        console.warn("[TTS] Browser FAILED:", error.message);
        throw error;
      }
    };

    // Chain: xAI Grok FIRST → Kokoro → Browser as last resort.
    // NVIDIA Riva removed (requires nvidia-riva-client + Docker GPU runtime, not available)
    const chain = [tryXai];
    if (this.tts_kokoro) chain.push(tryKokoro);
    chain.push(tryBrowser);

    for (const backend of chain) {
      try {
        await backend();
        return; // success — stop trying
      } catch (_) {
        // try next
      }
    }
    console.error("%c[TTS] ALL BACKENDS FAILED — no audio", "color: red; font-weight: bold; font-size: 14px");
  },

  chunkText(text, { maxChunkLength = 135, lineSeparator = "..." } = {}) {
    const INC_LIMIT = maxChunkLength * 2;
    const MIN_CHUNK_LENGTH = 20; // minimum length for a chunk before merging

    // Only split by ,/word if needed (unchanged)
    const splitDeep = (seg) => {
      if (seg.length <= INC_LIMIT) return [seg];
      const byComma = seg.match(/[^,]+(?:,|$)/g);
      if (byComma.length > 1)
        return byComma.flatMap((p, i) =>
          splitDeep(i < byComma.length - 1 ? p : p.replace(/,$/, ""))
        );
      const out = [];
      let part = "";
      for (const word of seg.split(/\s+/)) {
        const need = part ? part.length + 1 + word.length : word.length;
        if (need <= maxChunkLength) {
          part += (part ? " " : "") + word;
        } else {
          if (part) out.push(part);
          if (word.length > maxChunkLength) {
            for (let i = 0; i < word.length; i += maxChunkLength)
              out.push(word.slice(i, i + maxChunkLength));
            part = "";
          } else {
            part = word;
          }
        }
      }
      if (part) out.push(part);
      return out;
    };

    // Only split on [.!?] followed by space
    const sentenceTokens = (line) => {
      const toks = [];
      let start = 0;
      for (let i = 0; i < line.length; i++) {
        const c = line[i];
        if (
          (c === "." || c === "!" || c === "?") &&
          /\s/.test(line[i + 1] || "")
        ) {
          toks.push(line.slice(start, i + 1));
          i += 1;
          start = i + 1;
        }
      }
      if (start < line.length) toks.push(line.slice(start));
      return toks;
    };

    // Step 1: Split all newlines into individual chunks first
    let initialChunks = [];
    const lines = text.split(/\n+/).filter((l) => l.trim());

    for (const line of lines) {
      if (!line.trim()) continue;
      // Process each line into sentence tokens and add to chunks
      const sentences = sentenceTokens(line.trim());
      initialChunks.push(...sentences);
    }

    // Step 2: Merge short chunks until they meet minimum length criteria
    const finalChunks = [];
    let currentChunk = "";

    for (let i = 0; i < initialChunks.length; i++) {
      const chunk = initialChunks[i];

      // If current chunk is empty, start with this chunk
      if (!currentChunk) {
        currentChunk = chunk;
        // If this is the last chunk or it's already long enough, add it
        if (
          i === initialChunks.length - 1 ||
          currentChunk.length >= MIN_CHUNK_LENGTH
        ) {
          finalChunks.push(currentChunk);
          currentChunk = "";
        }
        continue;
      }

      // Current chunk exists, check if we should merge
      if (currentChunk.length < MIN_CHUNK_LENGTH) {
        // Try to merge with separator
        const merged = currentChunk + " " + lineSeparator + " " + chunk;

        // Check if merged chunk fits within max length
        if (merged.length <= maxChunkLength) {
          currentChunk = merged;
        } else {
          // Doesn't fit, add current chunk and start new one
          finalChunks.push(currentChunk);
          currentChunk = chunk;
        }
      } else {
        // Current chunk is already long enough, add it and start new one
        finalChunks.push(currentChunk);
        currentChunk = chunk;
      }

      // If this is the last chunk, add whatever is in the buffer
      if (i === initialChunks.length - 1 && currentChunk) {
        finalChunks.push(currentChunk);
      }
    }

    return finalChunks.map((chunk) => chunk.trimEnd());
  },

  // Show a prompt to user to enable audio (only once until user interacts)
  _audioPromptShown: false,
  _audioPromptNotified: false,
  showAudioPermissionPrompt() {
    if (this._audioPromptShown) return;
    this._audioPromptShown = true;

    // Only show the UI notification once per page load
    if (!this._audioPromptNotified) {
      this._audioPromptNotified = true;
      shortcuts.frontendNotification({
        type: "info",
        message: "Click anywhere to enable audio playback",
        displayTime: 5000,
        frontendOnly: true,
      });
      console.log("Please click anywhere on the page to enable audio playback");
    }

    // Reset throttle after 30s (longer window to reduce spam)
    setTimeout(() => { this._audioPromptShown = false; }, 30000);
  },

  // Browser TTS — rejects if speechSynthesis is unavailable or has no voices
  async speakWithBrowser(text, waitForPrevious = false, terminator = null) {
    if (!this.synth) throw new Error("speechSynthesis not available");

    // Check for available voices (may load async on first call)
    let voices = this.synth.getVoices();
    if (!voices.length) {
      // Some browsers load voices asynchronously — wait briefly
      await new Promise((r) => setTimeout(r, 200));
      voices = this.synth.getVoices();
    }
    if (!voices.length) throw new Error("No browser TTS voices available");

    // wait for previous to finish if requested
    while (waitForPrevious && this.isSpeaking) await sleep(25);
    if (terminator && terminator()) return;

    // stop previous if any
    this.stopAudio();

    return new Promise((resolve, reject) => {
      this.browserUtterance = new SpeechSynthesisUtterance(text);
      this.browserUtterance.onstart = () => {
        this.isSpeaking = true;
      };
      this.browserUtterance.onend = () => {
        this.isSpeaking = false;
        resolve();
      };
      this.browserUtterance.onerror = (event) => {
        this.isSpeaking = false;
        // Ignore interruptions or cancellations as fatal errors
        if (event.error === 'interrupted' || event.error === 'canceled') {
          return resolve();
        }
        reject(new Error(`Browser TTS error: ${event.error}`));
      };
      this.synth.speak(this.browserUtterance);
    });
  },

  // Generic Speech Provider TTS (xAI, OpenAI, ElevenLabs, etc.)
  async speakWithProvider(providerId, text, voice = "default", waitForPrevious = false, terminator = null) {
    try {
      console.log(`%c[TTS] Provider "${providerId}" synthesizing: "${text.substring(0, 40)}..."`, "color: #f80");
      const ttsStart = Date.now();
      const fetchFn = globalThis.fetchApi || fetch;
      const response = await fetchFn(`/api/speech/providers/${providerId}/synthesize/json`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, voice, format: "wav" }),
      });
      const data = await response.json();
      console.log(`[TTS] Provider "${providerId}" response in ${Date.now() - ttsStart}ms, success=${data.success}`);

      if (!data.success || !data.audio) {
        throw new Error(data.error || `Provider ${providerId} returned no audio`);
      }

      while (waitForPrevious && this.isSpeaking) await sleep(25);
      if (terminator && terminator()) return;
      this.stopAudio();

      console.log(`%c[TTS] Playing ${providerId} audio (${data.size_bytes || '?'} bytes, ${data.latency_ms || '?'}ms)`, "color: #f80");
      await this.playAudio(data.audio);
    } catch (error) {
      console.error(`[TTS] Provider "${providerId}" error:`, error);
      throw new Error(`Provider ${providerId}: ${error.message || error}`);
    }
  },

  // Kokoro TTS
  async speakWithKokoro(text, waitForPrevious = false, terminator = null) {
    try {
      // synthesize on the backend
      console.log(`[TTS] ===== STARTING TTS =====`);
      console.log(`[TTS] Text: "${text.substring(0, 50)}..."`);
      const ttsStart = Date.now();
      const response = await sendJsonData("/synthesize", { text });
      console.log(`[TTS] Server response: ${Date.now() - ttsStart}ms`);

      // wait for previous to finish if requested
      while (waitForPrevious && this.isSpeaking) await sleep(25);
      if (terminator && terminator()) return;

      // stop previous if any
      this.stopAudio();

      if (response.success) {
        console.log(`[TTS] Playing audio...`);
        const playStart = Date.now();
        if (response.audio_parts) {
          // Multiple chunks - play sequentially
          for (const audioPart of response.audio_parts) {
            if (terminator && terminator()) return;
            await this.playAudio(audioPart);
            await sleep(100); // Brief pause
          }
        } else if (response.audio) {
          // Single audio
          await this.playAudio(response.audio);
        }
      } else {
        throw new Error(response.error || "Synthesis returned success=false");
      }
      console.log(`[TTS] ===== COMPLETE: ${Date.now() - ttsStart}ms =====`);
    } catch (error) {
      console.error("Kokoro TTS internal error:", error);
      throw new Error(`Kokoro TTS error: ${error.message || error}`);
    }
  },

  // Play base64 audio using Blob URL — creates new Audio each time to avoid AbortError
  async playAudio(base64Audio) {
    const audioSize = base64Audio ? base64Audio.length : 0;
    console.log(`%c[TTS] playAudio: ${audioSize} base64 chars (~${Math.round(audioSize * 0.75 / 1024)}KB)`, "color: #0f0; font-weight: bold");

    return new Promise((resolve, reject) => {
      let blobUrl;
      try {
        const binaryString = atob(base64Audio);
        const bytes = new Uint8Array(binaryString.length);
        for (let i = 0; i < binaryString.length; i++) {
          bytes[i] = binaryString.charCodeAt(i);
        }
        const blob = new Blob([bytes], { type: 'audio/wav' });
        blobUrl = URL.createObjectURL(blob);
      } catch (e) {
        console.error("[TTS] Failed to decode base64 audio:", e);
        return reject(e);
      }

      // Create a NEW Audio element each time (reusing causes AbortError)
      const audio = new Audio(blobUrl);
      this.audioEl = audio;
      this.currentAudio = audio;

      audio.onplay = () => {
        this.isSpeaking = true;
        console.log("%c[TTS] >>> AUDIO PLAYING >>>", "color: #0f0; font-size: 14px; font-weight: bold");
      };
      audio.onended = () => {
        this.isSpeaking = false;
        this.currentAudio = null;
        URL.revokeObjectURL(blobUrl);
        console.log("[TTS] Audio ended normally");
        resolve();
      };
      audio.onerror = (error) => {
        this.isSpeaking = false;
        this.currentAudio = null;
        URL.revokeObjectURL(blobUrl);
        console.error("[TTS] Audio element error:", error);
        reject(error);
      };

      audio.play().then(() => {
        console.log("[TTS] audio.play() resolved OK");
      }).catch((error) => {
        this.isSpeaking = false;
        this.currentAudio = null;
        URL.revokeObjectURL(blobUrl);
        console.error(`[TTS] audio.play() REJECTED: ${error.name}: ${error.message}`);

        if (error.name === "NotAllowedError") {
          console.warn("[TTS] Autoplay blocked — user needs to click page first");
          this.showAudioPermissionPrompt();
          this.userHasInteracted = false;
        }

        if (error.name === "AbortError") {
          return resolve();
        }

        reject(error);
      });
    });
  },

  // Stop current speech chain
  stop() {
    this.stopAudio(); // stop current audio immediately
    if (this.ttsStream) this.ttsStream.stopped = true; // set stop on current stream
  },

  // Stop current speech audio
  stopAudio() {
    if (this.synth?.speaking) {
      this.synth.cancel();
    }

    if (this.audioEl) {
      this.audioEl.pause();
      this.audioEl.currentTime = 0;
    }
    this.currentAudio = null;
    this.isSpeaking = false;
  },

  // Clean text for TTS
  cleanText(text) {
    // Use SUB character (ASCII 26, 0x1A) for placeholders to avoid conflicts with actual text
    const SUB = "\x1A"; // non-printable substitute character
    const codePlaceholder = SUB + "code" + SUB;
    const tablePlaceholder = SUB + "table" + SUB;

    // Helper function to handle both closed and unclosed patterns
    // replacement can be a string or null (to remove)
    function handlePatterns(
      inputText,
      closedPattern,
      unclosedPattern,
      replacement
    ) {
      // Process closed patterns first
      let processed = inputText.replace(closedPattern, replacement || "");

      // If the text changed, it means we found and replaced closed patterns
      if (processed !== inputText) {
        return processed;
      } else {
        // No closed patterns found, check for unclosed ones
        const unclosedMatch = inputText.match(unclosedPattern);
        if (unclosedMatch) {
          // Replace the unclosed pattern
          return inputText.replace(unclosedPattern, replacement || "");
        }
      }

      // No patterns found, return original
      return inputText;
    }

    // Handle code blocks
    text = handlePatterns(
      text,
      /```(?:[a-zA-Z0-9]*\n)?[\s\S]*?```/g, // closed code blocks
      /```(?:[a-zA-Z0-9]*\n)?[\s\S]*$/g, // unclosed code blocks
      codePlaceholder
    );

    // Replace inline code ticks with content preserved
    text = text.replace(/`([^`]*)`/g, "$1"); // remove backticks but keep content

    // Handle HTML tags
    text = handlePatterns(
      text,
      /<[a-zA-Z][a-zA-Z0-9]*>.*?<\/[a-zA-Z][a-zA-Z0-9]*>/gs, // closed HTML tags
      /<[a-zA-Z][a-zA-Z0-9]*>[\s\S]*$/g, // unclosed HTML tags
      "" // remove HTML tags completely
    );

    // Handle self-closing HTML tags
    text = handlePatterns(
      text,
      /<[a-zA-Z][a-zA-Z0-9]*(\/| [^>]*\/>)/g, // complete self-closing tags
      /<[a-zA-Z][a-zA-Z0-9]* [^>]*$/g, // incomplete self-closing tags
      ""
    );

    // Remove markdown links: [label](url) → label
    text = text.replace(/\[([^\]]+)\]\([^\)]+\)/g, "$1");

    // Remove markdown formatting: *, _, #
    text = text.replace(/[*_#]+/g, "");

    // Handle tables - both complete and partial
    // Check if text contains a table-like pattern
    if (text.includes("|")) {
      // Find consecutive lines with | characters (table rows)
      const tableLines = text
        .split("\n")
        .filter((line) => line.includes("|") && line.trim().startsWith("|"));
      if (tableLines.length > 0) {
        // Replace each table line with a placeholder
        for (const line of tableLines) {
          text = text.replace(line, tablePlaceholder);
        }
      } else {
        // Just handle individual table rows
        text = text.replace(/\|[^\n]*\|/g, tablePlaceholder);
      }
    }

    // Remove emojis and private unicode blocks
    text = text.replace(
      /([\u2700-\u27BF]|[\uE000-\uF8FF]|\uD83C[\uDC00-\uDFFF]|\uD83D[\uDC00-\uDFFF]|[\u2011-\u26FF]|\uD83E[\uDD10-\uDDFF])/g,
      ""
    );

    // Replace URLs with just the domain name
    text = text.replace(/https?:\/\/[^\s]+/g, (match) => {
      try {
        return new URL(match).hostname;
      } catch {
        return "";
      }
    });

    // Remove email addresses
    // text = text.replace(/\S+@\S+/g, "");

    // Replace UUIDs with 'UUID'
    text = text.replace(
      /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/g,
      "UUID"
    );

    // Collapse multiple spaces/tabs to a single space, but preserve newlines
    text = text.replace(/[ \t]+/g, " ");

    // Function to merge consecutive placeholders of any type
    function mergePlaceholders(txt, placeholder, replacement) {
      // Create regex for consecutive placeholders (with possible whitespace between)
      const regex = new RegExp(placeholder + "\\s*" + placeholder, "g");
      // Merge consecutive placeholders until no more found
      while (regex.test(txt)) {
        txt = txt.replace(regex, placeholder);
      }
      // Replace all remaining placeholders with human-readable text
      return txt.replace(new RegExp(placeholder, "g"), replacement);
    }

    // Apply placeholder merging for both types
    text = mergePlaceholders(text, codePlaceholder, "See code attached ...");
    text = mergePlaceholders(text, tablePlaceholder, "See table attached ...");

    // Trim leading/trailing whitespace
    text = text.trim();

    return text;
  },

  // Initialize microphone input
  async initMicrophone() {
    if (this.microphoneInput) return this.microphoneInput;

    this.microphoneInput = new MicrophoneInput(async (text, isFinal) => {
      if (isFinal) {
        this.sendMessage(text);
      }
    });

    const initialized = await this.microphoneInput.initialize();
    return initialized ? this.microphoneInput : null;
  },

  async sendMessage(text) {
    text = "(voice) " + text;
    updateChatInput(text);
    if (!this.microphoneInput.messageSent) {
      this.microphoneInput.messageSent = true;
      await sendMessage();
    }
  },

  // Request microphone permission - delegate to MicrophoneInput
  async requestMicrophonePermission() {
    return this.microphoneInput
      ? this.microphoneInput.requestPermission()
      : MicrophoneInput.prototype.requestPermission.call(null);
  },
};

// Microphone Input Class (simplified for store integration)
class MicrophoneInput {
  constructor(updateCallback) {
    this.mediaRecorder = null;
    this.audioChunks = [];
    this.lastChunk = [];
    this.updateCallback = updateCallback;
    this.messageSent = false;
    this.audioContext = null;
    this.mediaStreamSource = null;
    this.analyserNode = null;
    this._status = Status.INACTIVE;
    this.lastAudioTime = null;
    this.waitingTimer = null;
    this.silenceStartTime = null;
    this.hasStartedRecording = false;
    this.analysisFrame = null;
  }

  get status() {
    return this._status;
  }

  set status(newStatus) {
    if (this._status === newStatus) return;

    const oldStatus = this._status;
    this._status = newStatus;
    console.log(`Mic status changed from ${oldStatus} to ${newStatus}`);

    this.handleStatusChange(oldStatus, newStatus);
  }

  async initialize() {
    // Set status to activating at the start of initialization
    this.status = Status.ACTIVATING;
    try {
      // get selected device from microphone settings
      const selectedDevice = microphoneSettingStore.getSelectedDevice();

      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          deviceId:
            selectedDevice && selectedDevice.deviceId
              ? { exact: selectedDevice.deviceId }
              : undefined,
          echoCancellation: true,
          noiseSuppression: true,
          channelCount: 1,
        },
      });

      // Try to use audio/webm;codecs=opus (most compatible) or fall back to default
      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus') 
        ? 'audio/webm;codecs=opus' 
        : (MediaRecorder.isTypeSupported('audio/webm') ? 'audio/webm' : '');
      this.mediaRecorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);
      console.log("[Mic] MediaRecorder created with mimeType:", this.mediaRecorder.mimeType || 'default');
      this.mediaRecorder.ondataavailable = (event) => {
        console.log(`[Mic] Data available: ${event.data.size} bytes, status: ${this.status}`);
        if (
          event.data.size > 0 &&
          (this.status === Status.RECORDING || this.status === Status.WAITING || this.status === Status.PROCESSING)
        ) {
          if (this.lastChunk) {
            this.audioChunks.push(this.lastChunk);
            this.lastChunk = null;
          }
          this.audioChunks.push(event.data);
          console.log(`[Mic] Added audio chunk, total chunks: ${this.audioChunks.length}`);
        } else if (this.status === Status.LISTENING) {
          this.lastChunk = event.data;
          console.log(`[Mic] Saved last chunk while listening`);
        }
      };

      this.setupAudioAnalysis(stream);
      return true;
    } catch (error) {
      console.error("Microphone initialization error:", error);
      toast("Failed to access microphone. Please check permissions.", "error");
      return false;
    }
  }

  handleStatusChange(oldStatus, newStatus) {
    if (newStatus != Status.RECORDING) {
      this.lastChunk = null;
    }

    switch (newStatus) {
      case Status.INACTIVE:
        this.handleInactiveState();
        break;
      case Status.LISTENING:
        this.handleListeningState();
        break;
      case Status.RECORDING:
        this.handleRecordingState();
        break;
      case Status.WAITING:
        this.handleWaitingState();
        break;
      case Status.PROCESSING:
        this.handleProcessingState();
        break;
    }
  }

  handleInactiveState() {
    this.stopRecording();
    this.stopAudioAnalysis();
    if (this.waitingTimer) {
      clearTimeout(this.waitingTimer);
      this.waitingTimer = null;
    }
    // Clear audio chunks when fully stopped
    this.audioChunks = [];
    this.lastChunk = null;
  }

  handleListeningState() {
    this.stopRecording();
    this.audioChunks = [];
    this.hasStartedRecording = false;
    this.silenceStartTime = null;
    this.lastAudioTime = null;
    this.messageSent = false;
    this.startAudioAnalysis();
  }

  handleRecordingState() {
    if (!this.hasStartedRecording && this.mediaRecorder.state !== "recording") {
      this.hasStartedRecording = true;
      this.mediaRecorder.start(1000);
      console.log("Speech started");
    }
    if (this.waitingTimer) {
      clearTimeout(this.waitingTimer);
      this.waitingTimer = null;
    }
  }

  handleWaitingState() {
    console.log("[Mic] In waiting state, will process soon...");
    this.waitingTimer = setTimeout(() => {
      if (this.status === Status.WAITING) {
        console.log("[Mic] Wait timeout, going to processing...");
        this.status = Status.PROCESSING;
      }
    }, store.stt_waiting_timeout);
  }

  handleProcessingState() {
    this.stopRecording();
    this.process();
  }

  setupAudioAnalysis(stream) {
    this.audioContext = new (window.AudioContext ||
      window.webkitAudioContext)();
    this.mediaStreamSource = this.audioContext.createMediaStreamSource(stream);
    this.analyserNode = this.audioContext.createAnalyser();
    this.analyserNode.fftSize = 2048;
    this.analyserNode.minDecibels = -90;
    this.analyserNode.maxDecibels = -10;
    this.analyserNode.smoothingTimeConstant = 0.85;
    this.mediaStreamSource.connect(this.analyserNode);
  }

  startAudioAnalysis() {
    const analyzeFrame = () => {
      if (this.status === Status.INACTIVE) return;

      const dataArray = new Uint8Array(this.analyserNode.fftSize);
      this.analyserNode.getByteTimeDomainData(dataArray);

      let sum = 0;
      for (let i = 0; i < dataArray.length; i++) {
        const amplitude = (dataArray[i] - 128) / 128;
        sum += amplitude * amplitude;
      }
      const rms = Math.sqrt(sum / dataArray.length);
      const now = Date.now();

      // Update status based on audio level (ignore if TTS is speaking)
      const threshold = store.stt_silence_threshold;  // Direct threshold, no transform
      if (rms > threshold) {
        this.lastAudioTime = now;
        this.silenceStartTime = null;

        if (
          (this.status === Status.LISTENING ||
            this.status === Status.WAITING) &&
          !store.isSpeaking
        ) {
          // Clear waiting timer if we're transitioning from waiting back to recording
          if (this.status === Status.WAITING && this.waitingTimer) {
            clearTimeout(this.waitingTimer);
            this.waitingTimer = null;
            console.log(`[Mic] Voice detected while waiting, cleared timer, resuming recording...`);
          } else {
            console.log(`[Mic] Voice detected (rms: ${rms.toFixed(4)} > threshold: ${threshold.toFixed(4)}), starting recording...`);
          }
          this.status = Status.RECORDING;
        }
      } else if (this.status === Status.RECORDING) {
        if (!this.silenceStartTime) {
          this.silenceStartTime = now;
          console.log(`[Mic] Silence detected (rms: ${rms.toFixed(4)} < threshold: ${threshold.toFixed(4)}), waiting...`);
        }

        const silenceDuration = now - this.silenceStartTime;
        if (silenceDuration >= store.stt_silence_duration) {
          console.log(`[Mic] Silence for ${silenceDuration}ms, stopping recording...`);
          this.status = Status.WAITING;
        }
      }

      this.analysisFrame = requestAnimationFrame(analyzeFrame);
    };

    this.analysisFrame = requestAnimationFrame(analyzeFrame);
  }

  stopAudioAnalysis() {
    if (this.analysisFrame) {
      cancelAnimationFrame(this.analysisFrame);
      this.analysisFrame = null;
    }
  }

  stopRecording() {
    if (this.mediaRecorder?.state === "recording") {
      this.mediaRecorder.stop();
      this.hasStartedRecording = false;
    }
  }

  densify(x) {
    return Math.exp(-5 * (1 - x));
  }

  async process() {
    const processStart = Date.now();
    console.log(`[STT] Processing ${this.audioChunks.length} audio chunks...`);
    if (this.audioChunks.length === 0) {
      this.status = Status.LISTENING;
      return;
    }

    // Use the actual MIME type from MediaRecorder (usually audio/webm)
    const mimeType = this.mediaRecorder?.mimeType || 'audio/webm';
    const audioBlob = new Blob(this.audioChunks, { type: mimeType });
    console.log(`[STT] Audio blob size: ${audioBlob.size} bytes, type: ${mimeType}`);
    const base64 = await this.convertBlobToBase64Wav(audioBlob);
    console.log(`[STT] Base64 length: ${base64.length} chars`);

    try {
      // Get the audio format from MediaRecorder
      const audioFormat = this.mediaRecorder?.mimeType?.includes('webm') ? 'webm' : 'wav';
      console.log(`[STT] Sending to /transcribe (format: ${audioFormat})...`);
      const startTime = Date.now();
      const result = await sendJsonData("/transcribe", { audio: base64, format: audioFormat });
      console.log(`[STT] Response in ${Date.now() - startTime}ms:`, result);
      const text = this.filterResult(result.text || "");

      if (text) {
        console.log("[STT] Transcription result:", text);
        await this.updateCallback(text, true);
      } else {
        console.log("[STT] No text returned from transcription");
      }
    } catch (error) {
      window.toastFetchError("Transcription error", error);
      console.error("[STT] Transcription error:", error);
    } finally {
      this.audioChunks = [];
      console.log(`[STT] Total processing time: ${Date.now() - processStart}ms`);
      console.log("[Mic] Processing complete, stopping...");
      this.status = Status.INACTIVE;
    }
  }

  convertBlobToBase64Wav(audioBlob) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onloadend = () => {
        const base64Data = reader.result.split(",")[1];
        resolve(base64Data);
      };
      reader.onerror = (error) => reject(error);
      reader.readAsDataURL(audioBlob);
    });
  }

  filterResult(text) {
    text = text.trim();
    let ok = false;
    while (!ok) {
      if (!text) break;
      if (text[0] === "{" && text[text.length - 1] === "}") break;
      if (text[0] === "(" && text[text.length - 1] === ")") break;
      if (text[0] === "[" && text[text.length - 1] === "]") break;
      ok = true;
    }
    if (ok) return text;
    else console.log(`Discarding transcription: ${text}`);
  }

  // Toggle microphone between active and inactive states
  async toggle() {
    const hasPermission = await this.requestPermission();
    if (!hasPermission) return;

    // Simple toggle: if not active, start. If active, stop.
    if (this.status === Status.INACTIVE || this.status === Status.ACTIVATING) {
      console.log("[Mic] Starting listening...");
      this.status = Status.LISTENING;
    } else {
      console.log("[Mic] Stopping...");
      this.status = Status.INACTIVE;
    }
  }

  // Request microphone permission
  async requestPermission() {
    try {
      await navigator.mediaDevices.getUserMedia({ audio: true });
      return true;
    } catch (err) {
      console.error("Error accessing microphone:", err);
      toast(
        "Microphone access denied. Please enable microphone access in your browser settings.",
        "error"
      );
      return false;
    }
  }
}

// Initialize speech store on Alpine init with small delay to ensure store is registered
document.addEventListener("alpine:init", () => {
  console.log("[Speech Store] Alpine init event fired");
  setTimeout(() => {
    console.log("[Speech Store] Calling init...");
    model.init();
    console.log("[Speech Store] Store registered:", !!Alpine.store('speech'));
  }, 100);
});

export const store = createStore("speech", model);

// Event listeners
document.addEventListener("settings-updated", () => store.loadSettings());

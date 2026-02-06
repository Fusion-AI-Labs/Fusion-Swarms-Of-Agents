// CUSTOM ISOLATED SPEECH STORE
// Completely separate from other systems
// Wired ONLY to speech model API
// Auto-play toggle wired to left sidebar speech toggle
// Multiple TTS providers - each isolated

import { createStore } from "/js/AlpineStore.js";
import { XAIVoiceAgent } from "./xai-websocket.js";
import { ElevenLabsClient } from "./elevenlabs-client.js";
import { OpenAITTSClient } from "./openai-tts-client.js";
import { DeepgramSTTClient } from "./deepgram-stt-client.js";

// Isolated speech configuration
const customSpeechStore = {
  // Speech Model Settings (isolated)
  speech_provider: "moonshot",
  speech_model: "kimi-k2.5",
  
  // TTS Provider Selection
  tts_enabled: true,
  tts_auto_play: true,  // This is synced with $store.preferences.speech
  tts_provider: "kokoro", // "kokoro", "xai", "elevenlabs", "openai"
  tts_kokoro: true,
  
  // API Keys for each provider (isolated)
  xai_api_key: "",
  elevenlabs_api_key: "",
  openai_api_key: "",
  deepgram_api_key: "",
  
  // Voice settings for each provider
  xai_voice: "Ara", // Ara, Rex, Sal, Eve, Leo
  elevenlabs_voice_id: "21m00Tcm4TlvDq8ikWAM", // Rachel
  openai_voice: "alloy", // alloy, echo, fable, onyx, nova, shimmer
  
  // STT Provider Selection
  stt_enabled: true,
  stt_provider: "whisper", // "whisper" or "deepgram"
  stt_model: "tiny",
  
  // Mic state
  mic_was_used: false,
  is_listening: false,
  is_recording: false,
  
  // Mic state
  mic_was_used: false,
  is_listening: false,
  is_recording: false,
  
  // Audio state
  audio: null,
  is_playing: false,
  
  // xAI WebSocket client
  xaiVoiceAgent: null,
  
  // Initialize
  init() {
    console.log("[CustomSpeech] Initializing isolated speech store...");
    this.loadSettings();
    this.preloadTTS();
  },
  
  // Load settings from backend
  async loadSettings() {
    try {
      const fn = globalThis.fetchApi || globalThis.fetch;
      const r = await fn('/settings_get', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'same-origin',
        body: JSON.stringify(null)
      });
      
      if (r.ok) {
        const data = await r.json();
        const settings = data.settings || data || {};
        
        // Only load speech-related settings
        this.speech_provider = settings.speech_model_provider || "moonshot";
        this.speech_model = settings.speech_model_name || "kimi-k2.5";
        this.tts_enabled = settings.tts_enabled !== false;
        this.tts_auto_play = settings.tts_auto_play !== false;
        this.tts_provider = settings.tts_provider || "kokoro";
        this.tts_kokoro = settings.tts_kokoro !== false;
        
        // Load API keys for each provider (isolated)
        this.xai_api_key = settings.xai_api_key || settings.api_keys?.xai || "";
        this.elevenlabs_api_key = settings.elevenlabs_api_key || settings.api_keys?.elevenlabs || "";
        this.openai_api_key = settings.openai_api_key || settings.api_keys?.openai || "";
        this.deepgram_api_key = settings.deepgram_api_key || settings.api_keys?.deepgram || "";
        
        // Load voice preferences
        this.xai_voice = settings.xai_voice || "Ara";
        this.elevenlabs_voice_id = settings.elevenlabs_voice_id || "21m00Tcm4TlvDq8ikWAM";
        this.openai_voice = settings.openai_voice || "alloy";
        
        // STT settings
        this.stt_enabled = settings.stt_enabled !== false;
        this.stt_provider = settings.stt_provider || "whisper";
        this.stt_model = settings.stt_model || "tiny";
        
        console.log("[CustomSpeech] Settings loaded:", this.speech_model);
      }
    } catch (e) {
      console.error("[CustomSpeech] Failed to load settings:", e);
    }
  },
  
  // Preload TTS
  async preloadTTS() {
    try {
      await fetch('/synthesize?text=test&preload=1');
      console.log("[CustomSpeech] TTS preloaded");
    } catch (e) {
      // Ignore preload errors
    }
  },
  
  // Mark mic as used (triggers auto-TTS)
  markMicUsed() {
    this.mic_was_used = true;
    console.log("[CustomSpeech] Mic marked as used");
  },
  
  // Clear mic flag
  clearMicUsed() {
    this.mic_was_used = false;
  },
  
  // Check if auto-TTS should play
  // Wired to left sidebar speech toggle ($store.preferences.speech)
  shouldAutoPlay() {
    // Check preferences store speech toggle
    const prefs = window.Alpine?.store("preferences");
    const speechEnabled = prefs ? prefs.speech : this.tts_auto_play;
    return this.tts_enabled && speechEnabled && this.mic_was_used;
  },
  
  // Toggle microphone
  async toggleMic() {
    if (this.is_listening || this.is_recording) {
      await this.stopListening();
    } else {
      await this.startListening();
    }
  },
  
  // Start listening
  async startListening() {
    this.markMicUsed();
    this.is_listening = true;
    console.log("[CustomSpeech] Started listening");
    
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      this.mediaRecorder = new MediaRecorder(stream);
      this.audioChunks = [];
      
      this.mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) this.audioChunks.push(e.data);
      };
      
      this.mediaRecorder.onstop = () => {
        this.processAudio();
      };
      
      this.mediaRecorder.start();
      this.is_recording = true;
      
      // Auto-stop after 10 seconds
      setTimeout(() => {
        if (this.is_recording) this.stopListening();
      }, 10000);
      
    } catch (e) {
      console.error("[CustomSpeech] Mic error:", e);
      this.is_listening = false;
      this.is_recording = false;
    }
  },
  
  // Stop listening
  async stopListening() {
    if (this.mediaRecorder && this.is_recording) {
      this.mediaRecorder.stop();
      this.mediaRecorder.stream.getTracks().forEach(t => t.stop());
    }
    this.is_listening = false;
    this.is_recording = false;
    console.log("[CustomSpeech] Stopped listening");
  },
  
  // Process recorded audio
  async processAudio() {
    if (this.audioChunks.length === 0) return;
    
    const blob = new Blob(this.audioChunks, { type: 'audio/webm' });
    this.audioChunks = [];
    
    // Convert to base64
    const reader = new FileReader();
    reader.readAsDataURL(blob);
    reader.onloadend = async () => {
      const base64 = reader.result.split(',')[1];
      await this.transcribe(base64);
    };
  },
  
  // Transcribe audio using speech model
  async transcribe(audioBase64) {
    try {
      console.log("[CustomSpeech] Transcribing...");
      
      const r = await fetch('/api/voice/transcribe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          audio: audioBase64,
          model: this.stt_model,
          format: 'webm'
        })
      });
      
      if (r.ok) {
        const data = await r.json();
        const text = data.text || data.transcription || "";
        console.log("[CustomSpeech] Transcribed:", text);
        
        if (text.trim()) {
          // Send message
          await this.sendMessage(text);
        }
      }
    } catch (e) {
      console.error("[CustomSpeech] Transcription error:", e);
    }
  },
  
  // Send message via speech model
  async sendMessage(text) {
    try {
      const context = window.AgentContext || {};
      const agentNum = context.number || 0;
      
      const r = await fetch('/message', {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json',
          'X-CSRFToken': window.csrfToken || ''
        },
        credentials: 'same-origin',
        body: JSON.stringify({
          message: text,
          agent_number: agentNum,
          speech_context: {
            provider: this.speech_provider,
            model: this.speech_model
          }
        })
      });
      
      if (r.ok) {
        console.log("[CustomSpeech] Message sent via speech model");
      }
    } catch (e) {
      console.error("[CustomSpeech] Send error:", e);
    }
  },
  
  // Speak text using TTS - Routes to selected provider
  async speak(text) {
    if (!this.tts_enabled || !text) return;
    
    console.log("[CustomSpeech] Speaking with provider:", this.tts_provider, text.substring(0, 50));
    
    try {
      // Stop any current audio
      this.stopAudio();
      
      // Route to selected TTS provider (each isolated)
      switch (this.tts_provider) {
        case "xai":
          await this.speakXAI(text);
          break;
        case "elevenlabs":
          await this.speakElevenLabs(text);
          break;
        case "openai":
          await this.speakOpenAI(text);
          break;
        case "kokoro":
        default:
          await this.speakKokoro(text);
          break;
      }
    } catch (e) {
      console.error("[CustomSpeech] TTS error:", e);
      // Fallback to Kokoro on error
      await this.speakKokoro(text);
    }
  },
  
  // Speak using Kokoro TTS
  async speakKokoro(text) {
    const r = await fetch('/synthesize', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text: text,
        voice: 'af_bella',
        speed: 1.0
      })
    });
    
    if (r.ok) {
      const data = await r.json();
      if (data.audio) {
        this.playAudio(data.audio);
      }
    }
  },
  
  // Speak using xAI Grok Voice Agent API
  async speakXAI(text) {
    const apiKey = this.xai_api_key || "";
    if (!apiKey) {
      console.warn("[CustomSpeech] No xAI API key, falling back to Kokoro");
      await this.speakKokoro(text);
      return;
    }
    
    try {
      console.log("[CustomSpeech] Connecting to xAI Voice Agent...");
      
      // Stop any current audio
      this.stopAudio();
      
      // Create xAI voice agent if not exists
      if (!this.xaiVoiceAgent) {
        this.xaiVoiceAgent = new XAIVoiceAgent(
          apiKey,
          // onAudioDelta - play audio chunks
          (audioDelta, responseId) => {
            this.playXAIAudio(audioDelta);
          },
          // onTranscript - log transcript
          (transcript, isDone) => {
            if (transcript) console.log("[xAI] TTS:", transcript);
          },
          // onError
          (error) => {
            console.error("[xAI] Voice Agent error:", error);
            this.is_playing = false;
          }
        );
      }
      
      // Connect if not connected
      if (!this.xaiVoiceAgent.connected) {
        await this.xaiVoiceAgent.connect("Ara"); // Voice: Ara, Rex, Sal, Eve, Leo
      }
      
      // Send text for TTS
      console.log("[CustomSpeech] Sending text to xAI:", text.substring(0, 50));
      this.is_playing = true;
      this.xaiVoiceAgent.sendText(text);
      
    } catch (e) {
      console.error("[CustomSpeech] xAI error:", e);
      this.is_playing = false;
      // Fallback to Kokoro
      await this.speakKokoro(text);
    }
  },
  
  // Play xAI audio (base64 PCM)
  playXAIAudio(base64Audio) {
    try {
      // Convert base64 PCM to AudioBuffer and play
      const audioData = atob(base64Audio);
      const arrayBuffer = new ArrayBuffer(audioData.length);
      const view = new Uint8Array(arrayBuffer);
      for (let i = 0; i < audioData.length; i++) {
        view[i] = audioData.charCodeAt(i);
      }
      
      // Convert to int16 PCM
      const pcmData = new Int16Array(arrayBuffer);
      
      // Create audio context
      const audioContext = new (window.AudioContext || window.webkitAudioContext)({
        sampleRate: 24000
      });
      
      const audioBuffer = audioContext.createBuffer(1, pcmData.length, 24000);
      const channelData = audioBuffer.getChannelData(0);
      
      // Convert int16 to float32
      for (let i = 0; i < pcmData.length; i++) {
        channelData[i] = pcmData[i] / 32768.0;
      }
      
      const source = audioContext.createBufferSource();
      source.buffer = audioBuffer;
      source.connect(audioContext.destination);
      source.start();
      
    } catch (e) {
      console.error("[CustomSpeech] xAI audio play error:", e);
    }
  },
  
  // Speak using ElevenLabs TTS - ISOLATED
  async speakElevenLabs(text) {
    const apiKey = this.elevenlabs_api_key || "";
    if (!apiKey) {
      console.warn("[CustomSpeech] No ElevenLabs API key, falling back to Kokoro");
      await this.speakKokoro(text);
      return;
    }
    
    try {
      console.log("[CustomSpeech] Using ElevenLabs TTS...");
      
      const client = new ElevenLabsClient(apiKey, this.elevenlabs_voice_id);
      
      await client.speak(
        text,
        () => { this.is_playing = true; },
        () => { this.is_playing = false; },
        (err) => {
          console.error("[ElevenLabs] Error:", err);
          this.is_playing = false;
          this.speakKokoro(text); // Fallback
        }
      );
      
    } catch (e) {
      console.error("[CustomSpeech] ElevenLabs error:", e);
      this.is_playing = false;
      await this.speakKokoro(text);
    }
  },
  
  // Speak using OpenAI TTS - ISOLATED
  async speakOpenAI(text) {
    const apiKey = this.openai_api_key || "";
    if (!apiKey) {
      console.warn("[CustomSpeech] No OpenAI API key, falling back to Kokoro");
      await this.speakKokoro(text);
      return;
    }
    
    try {
      console.log("[CustomSpeech] Using OpenAI TTS...");
      
      const client = new OpenAITTSClient(apiKey, this.openai_voice);
      
      await client.speak(
        text,
        () => { this.is_playing = true; },
        () => { this.is_playing = false; },
        (err) => {
          console.error("[OpenAI TTS] Error:", err);
          this.is_playing = false;
          this.speakKokoro(text); // Fallback
        }
      );
      
    } catch (e) {
      console.error("[CustomSpeech] OpenAI TTS error:", e);
      this.is_playing = false;
      await this.speakKokoro(text);
    }
  },
  
  // Play base64 audio
  playAudio(base64Audio) {
    try {
      const audioData = atob(base64Audio);
      const arrayBuffer = new Uint8Array(audioData.length);
      for (let i = 0; i < audioData.length; i++) {
        arrayBuffer[i] = audioData.charCodeAt(i);
      }
      
      const blob = new Blob([arrayBuffer], { type: 'audio/wav' });
      const url = URL.createObjectURL(blob);
      
      this.audio = new Audio(url);
      this.is_playing = true;
      
      this.audio.onended = () => {
        this.is_playing = false;
        URL.revokeObjectURL(url);
      };
      
      this.audio.play();
    } catch (e) {
      console.error("[CustomSpeech] Play error:", e);
      this.is_playing = false;
    }
  },
  
  // Stop audio
  stopAudio() {
    if (this.audio) {
      this.audio.pause();
      this.audio = null;
      this.is_playing = false;
    }
  }
};

// Create the store
const store = createStore("customSpeech", customSpeechStore);

// Initialize on Alpine init
document.addEventListener("alpine:init", () => {
  console.log("[CustomSpeech] Alpine init - creating store");
  store.init();
});

export { store };

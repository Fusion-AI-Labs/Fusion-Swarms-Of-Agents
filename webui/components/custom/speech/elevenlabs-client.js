// ElevenLabs TTS Client - Completely Isolated
// Direct API calls to ElevenLabs TTS endpoint

export class ElevenLabsClient {
  constructor(apiKey, voiceId = "21m00Tcm4TlvDq8ikWAM") {
    this.apiKey = apiKey;
    this.voiceId = voiceId; // Default: Rachel
    this.baseUrl = "https://api.elevenlabs.io/v1";
    this.audioContext = null;
  }

  async speak(text, onStart, onEnd, onError) {
    if (!this.apiKey) {
      onError?.(new Error("No ElevenLabs API key"));
      return;
    }

    try {
      console.log("[ElevenLabs] Requesting TTS...");
      
      const response = await fetch(
        `${this.baseUrl}/text-to-speech/${this.voiceId}/stream`,
        {
          method: "POST",
          headers: {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": this.apiKey
          },
          body: JSON.stringify({
            text: text,
            model_id: "eleven_turbo_v2_5", // Fastest model
            voice_settings: {
              stability: 0.5,
              similarity_boost: 0.75,
              style: 0.0,
              use_speaker_boost: true
            }
          })
        }
      );

      if (!response.ok) {
        throw new Error(`ElevenLabs error: ${response.status}`);
      }

      const audioBlob = await response.blob();
      const audioUrl = URL.createObjectURL(audioBlob);
      
      const audio = new Audio(audioUrl);
      
      audio.onplay = () => {
        console.log("[ElevenLabs] Playing audio...");
        onStart?.();
      };
      
      audio.onended = () => {
        console.log("[ElevenLabs] Audio complete");
        URL.revokeObjectURL(audioUrl);
        onEnd?.();
      };
      
      audio.onerror = (e) => {
        console.error("[ElevenLabs] Playback error:", e);
        URL.revokeObjectURL(audioUrl);
        onError?.(e);
      };

      await audio.play();
      
    } catch (error) {
      console.error("[ElevenLabs] TTS error:", error);
      onError?.(error);
    }
  }

  // Get available voices
  async getVoices() {
    if (!this.apiKey) return [];
    
    try {
      const response = await fetch(`${this.baseUrl}/voices`, {
        headers: { "xi-api-key": this.apiKey }
      });
      
      if (response.ok) {
        const data = await response.json();
        return data.voices || [];
      }
    } catch (e) {
      console.error("[ElevenLabs] Failed to get voices:", e);
    }
    return [];
  }
}

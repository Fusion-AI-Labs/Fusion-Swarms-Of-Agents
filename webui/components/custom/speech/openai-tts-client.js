// OpenAI TTS Client - Completely Isolated
// Direct API calls to OpenAI TTS endpoint

export class OpenAITTSClient {
  constructor(apiKey, voice = "alloy") {
    this.apiKey = apiKey;
    this.voice = voice; // alloy, echo, fable, onyx, nova, shimmer
    this.baseUrl = "https://api.openai.com/v1";
  }

  async speak(text, onStart, onEnd, onError) {
    if (!this.apiKey) {
      onError?.(new Error("No OpenAI API key"));
      return;
    }

    try {
      console.log("[OpenAI TTS] Requesting speech...");
      
      const response = await fetch(
        `${this.baseUrl}/audio/speech`,
        {
          method: "POST",
          headers: {
            "Authorization": `Bearer ${this.apiKey}`,
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            model: "tts-1", // tts-1 (fast) or tts-1-hd (high quality)
            voice: this.voice,
            input: text,
            speed: 1.0
          })
        }
      );

      if (!response.ok) {
        throw new Error(`OpenAI TTS error: ${response.status}`);
      }

      const audioBlob = await response.blob();
      const audioUrl = URL.createObjectURL(audioBlob);
      
      const audio = new Audio(audioUrl);
      
      audio.onplay = () => {
        console.log("[OpenAI TTS] Playing audio...");
        onStart?.();
      };
      
      audio.onended = () => {
        console.log("[OpenAI TTS] Audio complete");
        URL.revokeObjectURL(audioUrl);
        onEnd?.();
      };
      
      audio.onerror = (e) => {
        console.error("[OpenAI TTS] Playback error:", e);
        URL.revokeObjectURL(audioUrl);
        onError?.(e);
      };

      await audio.play();
      
    } catch (error) {
      console.error("[OpenAI TTS] Error:", error);
      onError?.(error);
    }
  }

  // Available voices
  getVoices() {
    return [
      { id: "alloy", name: "Alloy", description: "Neutral" },
      { id: "echo", name: "Echo", description: "Male" },
      { id: "fable", name: "Fable", description: "Male" },
      { id: "onyx", name: "Onyx", description: "Male" },
      { id: "nova", name: "Nova", description: "Female" },
      { id: "shimmer", name: "Shimmer", description: "Female" }
    ];
  }
}

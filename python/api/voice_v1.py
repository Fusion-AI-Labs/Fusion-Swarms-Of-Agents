"""
Voice API - REST endpoints for the Voice & Companion subsystem.

Provides HTTP endpoints for wake word, STT, TTS, camera,
screen capture, location, and notifications.
"""

import json
import logging
from typing import Any, Dict

logger = logging.getLogger("FusionVoiceAPI")


def register_voice_routes(app):
    """Register voice API routes with the Flask/Quart app."""

    @app.route("/api/voice/status", methods=["GET"])
    async def voice_status():
        """Get status of all voice subsystems."""
        from python.voice.wake_word import get_wake_word_detector
        from python.voice.stt import get_stt
        from python.voice.tts import get_tts

        detector = get_wake_word_detector()
        stt = get_stt()
        tts = get_tts()

        return {
            "wake_word": {"running": detector.is_running},
            "stt": {"backend": stt.backend},
            "tts": {"backend": tts.backend},
        }

    @app.route("/api/voice/wake-word/start", methods=["POST"])
    async def wake_word_start():
        """Start wake word detection."""
        from python.voice.wake_word import get_wake_word_detector
        detector = get_wake_word_detector()
        detector.start()
        return {"status": "started"}

    @app.route("/api/voice/wake-word/stop", methods=["POST"])
    async def wake_word_stop():
        """Stop wake word detection."""
        from python.voice.wake_word import get_wake_word_detector
        detector = get_wake_word_detector()
        detector.stop()
        return {"status": "stopped"}

    @app.route("/api/voice/transcribe", methods=["POST"])
    async def transcribe():
        """Transcribe an audio file."""
        from flask import request
        from python.voice.stt import get_stt

        data = await request.get_json() if hasattr(request, "get_json") else request.json
        audio_path = data.get("audio_path", "")
        if not audio_path:
            return {"error": "audio_path required"}, 400

        stt = get_stt()
        text = await stt.transcribe_file(audio_path)
        return {"text": text}

    @app.route("/api/voice/speak", methods=["POST"])
    async def speak():
        """Speak text aloud."""
        from flask import request
        from python.voice.tts import get_tts

        data = await request.get_json() if hasattr(request, "get_json") else request.json
        text = data.get("text", "")
        if not text:
            return {"error": "text required"}, 400

        tts = get_tts()
        ok = await tts.speak(text)
        return {"success": ok}

    @app.route("/api/voice/synthesize", methods=["POST"])
    async def synthesize():
        """Synthesize text to audio file."""
        from flask import request
        from python.voice.tts import get_tts

        data = await request.get_json() if hasattr(request, "get_json") else request.json
        text = data.get("text", "")
        output_path = data.get("output_path", "/tmp/fusion_tts_output.wav")

        tts = get_tts()
        ok = await tts.synthesize_to_file(text, output_path)
        return {"success": ok, "path": output_path}

    @app.route("/api/voice/camera/capture", methods=["POST"])
    async def camera_capture():
        """Capture a camera frame."""
        from python.voice.camera import get_camera
        camera = get_camera()
        path = camera.capture_frame()
        return {"path": path} if path else {"error": "Capture failed"}

    @app.route("/api/voice/camera/analyze", methods=["POST"])
    async def camera_analyze():
        """Capture and analyze with vision model."""
        from flask import request
        from python.voice.camera import get_camera

        data = await request.get_json() if hasattr(request, "get_json") else request.json
        prompt = data.get("prompt", "Describe what you see")

        camera = get_camera()
        result = await camera.capture_and_analyze(prompt)
        return result

    @app.route("/api/voice/screen/screenshot", methods=["POST"])
    async def screen_screenshot():
        """Take a screenshot."""
        from python.voice.screen import get_screen_capture
        screen = get_screen_capture()
        path = screen.screenshot()
        return {"path": path} if path else {"error": "Screenshot failed"}

    @app.route("/api/voice/screen/record", methods=["POST"])
    async def screen_record():
        """Record the screen."""
        from flask import request
        from python.voice.screen import get_screen_capture

        data = await request.get_json() if hasattr(request, "get_json") else request.json
        duration = data.get("duration", 10)

        screen = get_screen_capture()
        path = await screen.record(duration_seconds=duration)
        return {"path": path} if path else {"error": "Recording failed"}

    @app.route("/api/voice/location", methods=["GET"])
    async def get_location():
        """Get current location."""
        from python.voice.location import get_location_service
        loc = get_location_service()
        return await loc.get_location()

    @app.route("/api/voice/notify", methods=["POST"])
    async def push_notify():
        """Send a push notification."""
        from flask import request
        from python.voice.notifications import get_notification_service

        data = await request.get_json() if hasattr(request, "get_json") else request.json
        title = data.get("title", "Fusion Swarms")
        message = data.get("message", "")
        urgency = data.get("urgency", "normal")

        notifier = get_notification_service()
        results = await notifier.notify(title, message, urgency)
        return {"results": results}

    # --- Realtime Voice API (RT-001 to RT-012) ---

    @app.route("/api/voice/realtime/sessions", methods=["GET"])
    async def realtime_sessions():
        """List active realtime voice sessions."""
        from python.voice.realtime import get_realtime_handler
        handler = get_realtime_handler()
        return {"sessions": handler.get_active_sessions()}

    @app.route("/api/voice/realtime/config", methods=["GET"])
    async def realtime_default_config():
        """Get default realtime session configuration."""
        from python.voice.realtime import (
            RealtimeSessionConfig, AudioFormat, InputMode
        )
        return {
            "audio_formats": [f.value for f in AudioFormat],
            "input_modes": [m.value for m in InputMode],
            "defaults": RealtimeSessionConfig().to_dict()
                if hasattr(RealtimeSessionConfig, "to_dict")
                else {
                    "audio_format": "pcm16",
                    "sample_rate": 24000,
                    "input_mode": "server_vad",
                },
        }

    @app.route("/api/voice/realtime/voices", methods=["GET"])
    async def realtime_voices():
        """List available voice profiles."""
        return {"voices": [
            {"id": "default", "name": "Default", "provider": "auto"},
            {"id": "kokoro", "name": "Kokoro", "provider": "kokoro"},
            {"id": "espeak", "name": "eSpeak", "provider": "espeak"},
            {"id": "piper", "name": "Piper", "provider": "piper"},
        ]}

    # --- Voice Profile Switching (accents from different countries) ---

    @app.route("/api/voice/profiles", methods=["GET"])
    async def voice_profiles():
        """List all available female English voice profiles with accents."""
        from python.voice.tts import get_tts
        tts = get_tts()
        return {
            "current": tts.get_current_voice(),
            "voices": tts.list_voices(),
        }

    @app.route("/api/voice/profiles/by-accent", methods=["GET"])
    async def voice_profiles_by_accent():
        """List voice profiles grouped by accent/country."""
        from python.voice.tts import get_tts
        tts = get_tts()
        return {
            "current": tts.get_current_voice(),
            "accents": tts.list_voices_by_accent(),
        }

    @app.route("/api/voice/profiles/current", methods=["GET"])
    async def voice_current():
        """Get the currently active voice profile."""
        from python.voice.tts import get_tts
        tts = get_tts()
        return tts.get_current_voice()

    @app.route("/api/voice/profiles/switch", methods=["POST"])
    async def voice_switch():
        """Switch to a different voice profile.

        POST body: {"profile": "british-emma"}

        Available profiles include:
        American: american-heart, american-bella, american-sarah, american-nova, etc.
        British:  british-emma, british-isabella, british-alice, british-lily
        French:   french-siwis
        Indian:   indian-alpha, indian-beta
        Italian:  italian-sara
        Spanish:  spanish-dalia
        Brazilian: brazilian-dora
        Japanese: japanese-alpha, japanese-gongitsune
        Chinese:  chinese-xiaobei, chinese-xiaoni, chinese-xiaoxuan, chinese-yunxi
        """
        from flask import request
        from python.voice.tts import get_tts

        data = await request.get_json() if hasattr(request, "get_json") else request.json
        profile = data.get("profile", "")
        if not profile:
            return {"error": "profile name required"}, 400

        tts = get_tts()
        result = tts.set_voice(profile)
        if "error" in result:
            return result, 400
        return result

    # WebRTC endpoints
    from python.voice.webrtc import register_webrtc_routes
    register_webrtc_routes(app)

    logger.info("Realtime Voice API routes registered")

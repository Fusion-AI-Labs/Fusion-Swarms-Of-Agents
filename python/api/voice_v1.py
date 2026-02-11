"""
Voice API - REST endpoints for the Voice & Companion subsystem.

Provides HTTP endpoints for wake word, STT, TTS, camera,
screen capture, location, notifications, and Moshi realtime voice.
"""

import asyncio
import json
import logging
import os
import signal
import subprocess
import sys
import time
from typing import Any, Dict, Optional

logger = logging.getLogger("FusionVoiceAPI")

# ─── Moshi Server Process Management ─────────────────────────────────────────
# Paths to the existing Moshi installation and Q8 model files

MOSHI_VENV_PYTHON = "/mnt/extradrive1_2/0_1_LLM_Models_Database/moshi/venv/bin/python"
MOSHI_MODEL_DIR = "/mnt/extradrive1_2/0_1_LLM_Models_Database/moshi/moshika-pytorch-q8"
MOSHI_WEIGHT = os.path.join(MOSHI_MODEL_DIR, "model.q8.safetensors")
MOSHI_MIMI_WEIGHT = os.path.join(MOSHI_MODEL_DIR, "tokenizer-e351c8d8-checkpoint125.safetensors")
MOSHI_TOKENIZER = os.path.join(MOSHI_MODEL_DIR, "tokenizer_spm_32k_3.model")
MOSHI_CONFIG = os.path.join(MOSHI_MODEL_DIR, "config.json")
MOSHI_DEFAULT_PORT = 8998
MOSHI_STARTUP_TIMEOUT_SECS = 120  # Model loading can take 30-90s

_moshi_process: Optional[subprocess.Popen] = None
_moshi_port: int = MOSHI_DEFAULT_PORT
_moshi_start_time: float = 0.0


def _is_moshi_alive() -> bool:
    """Check if the Moshi server process is still running."""
    global _moshi_process
    if _moshi_process is None:
        return False
    poll = _moshi_process.poll()
    if poll is not None:
        # Process has exited
        _moshi_process = None
        return False
    return True


async def _check_moshi_ws_ready(port: int, timeout: float = 3.0) -> bool:
    """Check if the Moshi WebSocket endpoint is accepting connections."""
    import aiohttp
    try:
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=timeout)
        ) as session:
            ws_url = f"ws://localhost:{port}/api/chat"
            async with session.ws_connect(ws_url) as ws:
                # Moshi sends a handshake byte (0x00) on connect
                msg = await asyncio.wait_for(ws.receive(), timeout=2.0)
                if msg.type == aiohttp.WSMsgType.BINARY and msg.data == b"\x00":
                    await ws.close()
                    return True
                await ws.close()
                return True  # Connected even if handshake differs
    except Exception:
        return False


def _kill_moshi():
    """Kill the Moshi server process if running."""
    global _moshi_process
    if _moshi_process is not None:
        try:
            _moshi_process.terminate()
            try:
                _moshi_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                _moshi_process.kill()
                _moshi_process.wait(timeout=3)
            logger.info("Moshi server process terminated")
        except Exception as e:
            logger.warning(f"Error killing Moshi process: {e}")
        finally:
            _moshi_process = None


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

    @app.route("/api/voice/realtime/start", methods=["POST"])
    async def realtime_start():
        """Start the Moshi realtime voice server.
        
        Actually launches the Moshi Python server as a subprocess using the
        locally installed Q8 model. Waits for the server to be fully loaded
        and accepting WebSocket connections before returning success.
        """
        global _moshi_process, _moshi_port, _moshi_start_time
        from flask import request

        try:
            data = request.get_json(silent=True) or {}
            port = int(data.get("port", MOSHI_DEFAULT_PORT))
            device = data.get("device", "cuda")
            _moshi_port = port

            # Check if already running
            if _is_moshi_alive():
                ws_ready = await _check_moshi_ws_ready(port)
                return {
                    "success": True,
                    "message": "Moshi server is already running",
                    "port": port,
                    "ws_ready": ws_ready,
                    "pid": _moshi_process.pid if _moshi_process else None,
                    "uptime_secs": round(time.time() - _moshi_start_time, 1) if _moshi_start_time else 0
                }

            # Validate model files exist
            for path, name in [
                (MOSHI_VENV_PYTHON, "Moshi venv Python"),
                (MOSHI_WEIGHT, "Moshi Q8 model weights"),
                (MOSHI_MIMI_WEIGHT, "Mimi codec weights"),
                (MOSHI_TOKENIZER, "Text tokenizer"),
                (MOSHI_CONFIG, "Model config"),
            ]:
                if not os.path.exists(path):
                    return {
                        "success": False,
                        "error": f"{name} not found at: {path}"
                    }, 500

            # Build the launch command
            cmd = [
                MOSHI_VENV_PYTHON, "-m", "moshi.server",
                "--host", "0.0.0.0",
                "--port", str(port),
                "--moshi-weight", MOSHI_WEIGHT,
                "--mimi-weight", MOSHI_MIMI_WEIGHT,
                "--tokenizer", MOSHI_TOKENIZER,
                "--config-path", MOSHI_CONFIG,
                "--static", "none",
                "--device", device,
            ]

            logger.info(f"Launching Moshi server: {' '.join(cmd)}")

            # Kill any existing process first
            _kill_moshi()

            # Launch the Moshi server as a background subprocess
            _moshi_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                cwd=MOSHI_MODEL_DIR,
                preexec_fn=os.setsid,  # New process group for clean kill
            )
            _moshi_start_time = time.time()

            logger.info(f"Moshi server launched with PID {_moshi_process.pid}")

            # Poll for readiness (model loading takes 30-90s)
            ws_ready = False
            start_wait = time.time()
            while (time.time() - start_wait) < MOSHI_STARTUP_TIMEOUT_SECS:
                if not _is_moshi_alive():
                    # Process died — read output for error info
                    stdout_data = ""
                    if _moshi_process and _moshi_process.stdout:
                        try:
                            stdout_data = _moshi_process.stdout.read().decode("utf-8", errors="replace")[-2000:]
                        except Exception:
                            pass
                    return {
                        "success": False,
                        "error": "Moshi server process exited during startup",
                        "output": stdout_data
                    }, 500

                ws_ready = await _check_moshi_ws_ready(port, timeout=2.0)
                if ws_ready:
                    break

                await asyncio.sleep(2.0)

            if not ws_ready:
                return {
                    "success": False,
                    "error": f"Moshi server did not become ready within {MOSHI_STARTUP_TIMEOUT_SECS}s",
                    "pid": _moshi_process.pid if _moshi_process else None,
                    "hint": "Model may still be loading — check /api/voice/realtime/status"
                }, 504

            elapsed = round(time.time() - _moshi_start_time, 1)
            logger.info(f"Moshi server ready after {elapsed}s on port {port}")

            return {
                "success": True,
                "message": f"Moshi server started and ready (took {elapsed}s)",
                "port": port,
                "ws_url": f"ws://localhost:{port}/api/chat",
                "pid": _moshi_process.pid,
                "model": "moshika-pytorch-q8",
                "device": device
            }

        except Exception as e:
            logger.error(f"Failed to start Moshi server: {e}")
            return {"success": False, "error": str(e)}, 500

    @app.route("/api/voice/realtime/status", methods=["GET"])
    async def realtime_status():
        """Check the status of the Moshi realtime voice server."""
        try:
            alive = _is_moshi_alive()
            ws_ready = False
            pid = None
            uptime = 0

            if alive and _moshi_process:
                pid = _moshi_process.pid
                uptime = round(time.time() - _moshi_start_time, 1) if _moshi_start_time else 0
                ws_ready = await _check_moshi_ws_ready(_moshi_port, timeout=2.0)

            return {
                "success": True,
                "running": alive,
                "ws_ready": ws_ready,
                "port": _moshi_port,
                "ws_url": f"ws://localhost:{_moshi_port}/api/chat" if alive else None,
                "pid": pid,
                "uptime_secs": uptime,
                "model": "moshika-pytorch-q8" if alive else None
            }
        except Exception as e:
            logger.error(f"Failed to check Moshi status: {e}")
            return {"success": False, "error": str(e)}, 500

    @app.route("/api/voice/realtime/stop", methods=["POST"])
    async def realtime_stop():
        """Stop the Moshi realtime voice server."""
        try:
            was_running = _is_moshi_alive()
            pid = _moshi_process.pid if _moshi_process else None

            _kill_moshi()

            if was_running:
                logger.info(f"Moshi server stopped (was PID {pid})")
                return {
                    "success": True,
                    "message": f"Moshi server stopped (was PID {pid})"
                }
            else:
                return {
                    "success": True,
                    "message": "Moshi server was not running"
                }
        except Exception as e:
            logger.error(f"Failed to stop Moshi server: {e}")
            return {"success": False, "error": str(e)}, 500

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

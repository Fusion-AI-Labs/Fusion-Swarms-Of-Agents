"""
Speech Providers API — REST endpoints for all TTS/STT providers.

Auto-registered via register_speech_provider_routes(app).
Each provider has its own endpoints under /api/speech/providers/.
"""

import asyncio
import base64
import json
import logging
import time
from typing import Any, Dict

logger = logging.getLogger("SpeechProvidersAPI")


def register_speech_provider_routes(app):
    """Register all speech provider API routes with the Flask/Quart app."""

    from python.voice.providers import (
        ensure_discovered, list_tts_providers, list_stt_providers,
        get_tts_provider, get_stt_provider, reset_provider,
    )

    # Ensure all providers are discovered on first request
    ensure_discovered()

    # ── List all providers ──────────────────────────────────────
    @app.route("/api/speech/providers", methods=["GET"])
    async def speech_providers_list():
        """List all registered TTS and STT providers."""
        ensure_discovered()
        return {
            "tts": list_tts_providers(),
            "stt": list_stt_providers(),
        }

    @app.route("/api/speech/providers/tts", methods=["GET"])
    async def speech_tts_list():
        ensure_discovered()
        return list_tts_providers()

    @app.route("/api/speech/providers/stt", methods=["GET"])
    async def speech_stt_list():
        ensure_discovered()
        return list_stt_providers()

    # ── Provider health check ───────────────────────────────────
    @app.route("/api/speech/providers/<provider_id>/health", methods=["GET"])
    async def speech_provider_health(provider_id: str):
        """Check health of a specific provider (tries both TTS and STT).
        Returns a flat {ok, message, latency_ms} for the frontend store.
        """
        ensure_discovered()
        from flask import request
        config = _get_config(request)
        best = None

        try:
            p = get_tts_provider(provider_id, config)
            best = await p.health_check()
        except ValueError:
            pass
        except Exception as e:
            best = {"ok": False, "message": str(e), "latency_ms": 0}

        try:
            p = get_stt_provider(provider_id, config)
            stt_health = await p.health_check()
            # Use STT result if TTS didn't produce one, or merge
            if not best:
                best = stt_health
            elif stt_health.get("ok"):
                best["stt_ok"] = True
        except ValueError:
            pass
        except Exception as e:
            if not best:
                best = {"ok": False, "message": str(e), "latency_ms": 0}

        if not best:
            return {"ok": False, "message": f"Provider '{provider_id}' not found", "latency_ms": 0}, 404
        logger.info(f"Health check ({provider_id}): ok={best.get('ok')}, {best.get('message','')}")
        return best

    # ── Initialize provider ─────────────────────────────────────
    @app.route("/api/speech/providers/<provider_id>/init", methods=["POST"])
    async def speech_provider_init(provider_id: str):
        """Initialize a provider with config."""
        ensure_discovered()
        from flask import request
        data = request.get_json(silent=True) or {}
        config = data.get("config", {})
        results = {}

        try:
            p = get_tts_provider(provider_id, config)
            ok = await p.initialize()
            results["tts"] = {"initialized": ok}
        except ValueError:
            pass
        except Exception as e:
            results["tts"] = {"initialized": False, "error": str(e)}

        try:
            p = get_stt_provider(provider_id, config)
            ok = await p.initialize()
            results["stt"] = {"initialized": ok}
        except ValueError:
            pass
        except Exception as e:
            results["stt"] = {"initialized": False, "error": str(e)}

        if not results:
            return {"error": f"Provider '{provider_id}' not found"}, 404
        return results

    # ── Reset provider ──────────────────────────────────────────
    @app.route("/api/speech/providers/<provider_id>/reset", methods=["POST"])
    async def speech_provider_reset(provider_id: str):
        """Reset a provider instance (forces re-initialization on next use)."""
        ensure_discovered()
        reset_provider(provider_id)
        return {"status": "reset", "provider": provider_id}

    # ── TTS: Synthesize ─────────────────────────────────────────
    @app.route("/api/speech/providers/<provider_id>/synthesize", methods=["POST"])
    async def speech_synthesize(provider_id: str):
        """Synthesize text to speech using a specific provider.

        Body: {"text": str, "voice": str, "model": str, "format": str, "config": {}}
        Returns: audio bytes with appropriate Content-Type.
        """
        ensure_discovered()
        from flask import request, Response as FlaskResponse
        data = request.get_json(silent=True) or {}

        text = data.get("text", "")
        if not text:
            return {"error": "text required"}, 400

        voice = data.get("voice", "default")
        model = data.get("model", "default")
        fmt = data.get("format", "wav")
        config = data.get("config", {})

        try:
            provider = get_tts_provider(provider_id, config)
            if not provider.is_ready:
                await provider.initialize()

            t0 = time.time()
            audio_bytes = await provider.synthesize(text=text, voice=voice, model=model, output_format=fmt)
            latency = round((time.time() - t0) * 1000, 1)

            mime = {"wav": "audio/wav", "mp3": "audio/mpeg", "ogg": "audio/ogg",
                    "pcm": "audio/pcm", "flac": "audio/flac"}.get(fmt, "audio/wav")

            resp = FlaskResponse(audio_bytes, content_type=mime)
            resp.headers["X-Provider"] = provider_id
            resp.headers["X-Latency-Ms"] = str(latency)
            return resp

        except ValueError as e:
            return {"error": str(e)}, 404
        except Exception as e:
            logger.error(f"TTS error ({provider_id}): {e}")
            return {"error": str(e), "provider": provider_id}, 500

    # ── TTS: Synthesize (base64 JSON response) ──────────────────
    @app.route("/api/speech/providers/<provider_id>/synthesize/json", methods=["POST"])
    async def speech_synthesize_json(provider_id: str):
        """Same as synthesize but returns base64 audio in JSON."""
        ensure_discovered()
        from flask import request
        data = request.get_json(silent=True) or {}

        text = data.get("text", "")
        if not text:
            return {"error": "text required"}, 400

        voice = data.get("voice", "default")
        model = data.get("model", "default")
        fmt = data.get("format", "wav")
        config = data.get("config", {})

        try:
            provider = get_tts_provider(provider_id, config)
            if not provider.is_ready:
                await provider.initialize()

            t0 = time.time()
            audio_bytes = await provider.synthesize(text=text, voice=voice, model=model, output_format=fmt)
            latency = round((time.time() - t0) * 1000, 1)

            logger.info(f"TTS synthesize_json ({provider_id}): {len(audio_bytes)} bytes in {latency}ms")
            return {
                "success": True,
                "audio": base64.b64encode(audio_bytes).decode(),
                "format": fmt,
                "provider": provider_id,
                "latency_ms": latency,
                "size_bytes": len(audio_bytes),
            }
        except ValueError as e:
            return {"success": False, "error": str(e)}, 404
        except Exception as e:
            logger.error(f"TTS error ({provider_id}): {e}")
            return {"success": False, "error": str(e), "provider": provider_id}, 500

    # ── TTS: List voices ────────────────────────────────────────
    @app.route("/api/speech/providers/<provider_id>/voices", methods=["GET"])
    async def speech_provider_voices(provider_id: str):
        """List available voices for a TTS provider."""
        ensure_discovered()
        from flask import request
        config = _get_config(request)
        try:
            provider = get_tts_provider(provider_id, config)
            if not provider.is_ready:
                await provider.initialize()
            voices = await provider.list_voices()
            return {"voices": voices, "provider": provider_id}
        except ValueError as e:
            return {"error": str(e)}, 404
        except Exception as e:
            return {"error": str(e)}, 500

    # ── STT: Transcribe ─────────────────────────────────────────
    @app.route("/api/speech/providers/<provider_id>/transcribe", methods=["POST"])
    async def speech_transcribe(provider_id: str):
        """Transcribe audio using a specific STT provider.

        Body: {"audio": base64_str, "format": str, "language": str, "config": {}}
        Returns: {"text": str, "segments": list, "language": str, "duration": float}
        """
        ensure_discovered()
        from flask import request
        data = request.get_json(silent=True) or {}

        audio_b64 = data.get("audio", "")
        if not audio_b64:
            return {"error": "audio (base64) required"}, 400

        audio_bytes = base64.b64decode(audio_b64)
        audio_format = data.get("format", "wav")
        language = data.get("language", "en")
        config = data.get("config", {})

        try:
            provider = get_stt_provider(provider_id, config)
            if not provider.is_ready:
                await provider.initialize()

            t0 = time.time()
            result = await provider.transcribe(
                audio_data=audio_bytes,
                audio_format=audio_format,
                language=language,
            )
            latency = round((time.time() - t0) * 1000, 1)
            result["latency_ms"] = latency
            return result

        except ValueError as e:
            return {"error": str(e)}, 404
        except Exception as e:
            logger.error(f"STT error ({provider_id}): {e}")
            return {"error": str(e), "provider": provider_id}, 500

    # ── STT: Stream chunk ───────────────────────────────────────
    @app.route("/api/speech/providers/<provider_id>/transcribe/stream", methods=["POST"])
    async def speech_transcribe_stream(provider_id: str):
        """Process a streaming audio chunk.

        Body: {"audio": base64_str, "format": str, "language": str, "config": {}}
        Returns: {"partial": str, "is_final": bool}
        """
        ensure_discovered()
        from flask import request
        data = request.get_json(silent=True) or {}

        audio_b64 = data.get("audio", "")
        if not audio_b64:
            return {"error": "audio (base64) required"}, 400

        audio_bytes = base64.b64decode(audio_b64)
        config = data.get("config", {})

        try:
            provider = get_stt_provider(provider_id, config)
            if not provider.is_ready:
                await provider.initialize()

            result = await provider.transcribe_stream(
                audio_chunk=audio_bytes,
                audio_format=data.get("format", "wav"),
                language=data.get("language", "en"),
            )
            return result

        except ValueError as e:
            return {"error": str(e)}, 404
        except NotImplementedError as e:
            return {"error": str(e)}, 501
        except Exception as e:
            logger.error(f"STT stream error ({provider_id}): {e}")
            return {"error": str(e), "provider": provider_id}, 500

    # ── Multi-provider health ───────────────────────────────────
    @app.route("/api/speech/providers/health", methods=["GET"])
    async def speech_all_health():
        """Check health of all registered providers."""
        ensure_discovered()
        tts_providers = list_tts_providers()
        stt_providers = list_stt_providers()
        all_ids = set(list(tts_providers.keys()) + list(stt_providers.keys()))

        results = {}
        for pid in all_ids:
            results[pid] = {}
            if pid in tts_providers:
                try:
                    p = get_tts_provider(pid)
                    results[pid]["tts"] = await p.health_check()
                except Exception as e:
                    results[pid]["tts"] = {"ok": False, "message": str(e)}
            if pid in stt_providers:
                try:
                    p = get_stt_provider(pid)
                    results[pid]["stt"] = await p.health_check()
                except Exception as e:
                    results[pid]["stt"] = {"ok": False, "message": str(e)}
        return results

    # ── Personaplex-specific: List personas ────────────────────
    @app.route("/api/speech/providers/nvidia_personaplex/personas", methods=["GET"])
    async def personaplex_personas():
        """List available personas for NVIDIA Personaplex."""
        ensure_discovered()
        try:
            from python.voice.providers.nvidia_personaplex_provider import DEFAULT_PERSONAS
            return {
                "personas": DEFAULT_PERSONAS,
                "provider": "nvidia_personaplex"
            }
        except Exception as e:
            logger.error(f"Personaplex personas error: {e}")
            return {"error": str(e)}, 500

    # ── Personaplex-specific: Get config schema ─────────────────
    @app.route("/api/speech/providers/nvidia_personaplex/config", methods=["GET"])
    async def personaplex_config():
        """Get configuration schema for NVIDIA Personaplex."""
        ensure_discovered()
        try:
            provider = get_tts_provider("nvidia_personaplex")
            schema = provider.get_config_schema()
            return {
                "schema": schema,
                "provider": "nvidia_personaplex"
            }
        except Exception as e:
            logger.error(f"Personaplex config error: {e}")
            return {"error": str(e)}, 500

    # ── Personaplex-specific: Streaming STT start ───────────────
    @app.route("/api/speech/providers/nvidia_personaplex/transcribe/stream/start", methods=["POST"])
    async def personaplex_stream_start():
        """Start a streaming STT session for Personaplex."""
        ensure_discovered()
        from flask import request
        data = request.get_json(silent=True) or {}
        
        language = data.get("language", "en")
        config = data.get("config", {})
        
        try:
            provider = get_stt_provider("nvidia_personaplex", config)
            if not provider.is_ready:
                await provider.initialize()
            
            # Generate session ID
            import uuid
            session_id = str(uuid.uuid4())
            
            return {
                "success": True,
                "session_id": session_id,
                "provider": "nvidia_personaplex",
                "language": language,
                "message": "Streaming session started"
            }
        except Exception as e:
            logger.error(f"Personaplex stream start error: {e}")
            return {"success": False, "error": str(e)}, 500

    # ── Personaplex-specific: Streaming STT chunk ───────────────
    @app.route("/api/speech/providers/nvidia_personaplex/transcribe/stream/chunk", methods=["POST"])
    async def personaplex_stream_chunk():
        """Process a streaming audio chunk for Personaplex."""
        ensure_discovered()
        from flask import request
        data = request.get_json(silent=True) or {}
        
        audio_b64 = data.get("audio", "")
        is_final = data.get("is_final", False)
        
        if not audio_b64:
            return {"error": "audio (base64) required"}, 400
        
        try:
            audio_bytes = base64.b64decode(audio_b64)
            provider = get_stt_provider("nvidia_personaplex")
            
            result = await provider.transcribe_stream(audio_chunk=audio_bytes)
            result["is_final"] = is_final
            return result
        except Exception as e:
            logger.error(f"Personaplex stream chunk error: {e}")
            return {"error": str(e)}, 500

    # ── Personaplex-specific: Streaming STT stop ────────────────
    @app.route("/api/speech/providers/nvidia_personaplex/transcribe/stream/stop", methods=["POST"])
    async def personaplex_stream_stop():
        """Stop a streaming STT session for Personaplex."""
        ensure_discovered()
        try:
            provider = get_stt_provider("nvidia_personaplex")
            # Provider handles cleanup in shutdown
            return {
                "success": True,
                "provider": "nvidia_personaplex",
                "message": "Streaming session stopped"
            }
        except Exception as e:
            logger.error(f"Personaplex stream stop error: {e}")
            return {"error": str(e)}, 500

    logger.info("Speech provider routes registered")


def _get_config(request) -> dict:
    """Extract config from query params or empty dict."""
    try:
        return dict(request.args) if hasattr(request, "args") else {}
    except:
        return {}

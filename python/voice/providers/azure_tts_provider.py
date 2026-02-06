"""Azure Cognitive Services — Cloud TTS via Microsoft Speech SDK."""

import asyncio
import logging
import os
import time
from typing import Any, Dict, List

from python.voice.providers import BaseTTSProvider, register_tts

logger = logging.getLogger("provider.azure_tts")

try:
    import httpx
except ImportError:
    httpx = None


def _key():
    return os.environ.get("AZURE_SPEECH_KEY", "")

def _region():
    return os.environ.get("AZURE_SPEECH_REGION", "eastus")


@register_tts
class AzureTTS(BaseTTSProvider):
    provider_id = "azure_tts"
    provider_name = "Azure TTS"
    provider_type = "cloud"
    supports_streaming = True
    supports_ssml = True

    async def initialize(self) -> bool:
        self._ready = bool(_key())
        if not self._ready: logger.warning("AZURE_SPEECH_KEY not set")
        return self._ready

    async def synthesize(self, text: str, voice: str = "en-US-JennyNeural",
                         model: str = "default", output_format: str = "wav", **kwargs) -> bytes:
        if not self._ready: await self.initialize()
        key = _key()
        region = self.config.get("sp_azure_region", _region())
        voice_name = self.config.get("sp_azure_tts_voice", voice)
        fmt = {"wav": "riff-24khz-16bit-mono-pcm", "mp3": "audio-24khz-96kbitrate-mono-mp3",
               "ogg": "ogg-24khz-16bit-mono-opus"}.get(output_format, "riff-24khz-16bit-mono-pcm")
        style = self.config.get("sp_azure_style", "")
        rate = self.config.get("sp_azure_rate", "0%")
        pitch = self.config.get("sp_azure_pitch", "0%")

        ssml = f'''<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis"
            xmlns:mstts="https://www.w3.org/2001/mstts" xml:lang="en-US">
            <voice name="{voice_name}">
                <mstts:express-as style="{style}">
                    <prosody rate="{rate}" pitch="{pitch}">{text}</prosody>
                </mstts:express-as>
            </voice></speak>''' if style else f'''<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US">
            <voice name="{voice_name}">
                <prosody rate="{rate}" pitch="{pitch}">{text}</prosody>
            </voice></speak>'''

        url = f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1"
        async with httpx.AsyncClient(timeout=30) as c:
            r = await c.post(url, headers={
                "Ocp-Apim-Subscription-Key": key,
                "Content-Type": "application/ssml+xml",
                "X-Microsoft-OutputFormat": fmt,
            }, content=ssml.encode())
            r.raise_for_status()
            return r.content

    async def synthesize_stream(self, text: str, voice: str = "en-US-JennyNeural", **kwargs):
        key = _key()
        region = self.config.get("sp_azure_region", _region())
        voice_name = self.config.get("sp_azure_tts_voice", voice)
        ssml = f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US"><voice name="{voice_name}">{text}</voice></speak>'
        url = f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1"
        async with httpx.AsyncClient(timeout=60) as c:
            async with c.stream("POST", url, headers={
                "Ocp-Apim-Subscription-Key": key,
                "Content-Type": "application/ssml+xml",
                "X-Microsoft-OutputFormat": "raw-24khz-16bit-mono-pcm",
            }, content=ssml.encode()) as r:
                async for chunk in r.aiter_bytes(4096):
                    yield chunk

    async def list_voices(self) -> List[Dict[str, Any]]:
        key = _key()
        region = self.config.get("sp_azure_region", _region())
        if not key: return []
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r = await c.get(f"https://{region}.tts.speech.microsoft.com/cognitiveservices/voices/list",
                    headers={"Ocp-Apim-Subscription-Key": key})
                r.raise_for_status()
                return [{"id": v["ShortName"], "name": v["DisplayName"],
                         "gender": v.get("Gender","U"), "language": v.get("Locale","en-US")}
                        for v in r.json()[:50]]
        except:
            return [
                {"id": "en-US-JennyNeural", "name": "Jenny", "gender": "F", "language": "en-US"},
                {"id": "en-US-GuyNeural", "name": "Guy", "gender": "M", "language": "en-US"},
                {"id": "en-US-AriaNeural", "name": "Aria", "gender": "F", "language": "en-US"},
                {"id": "en-GB-SoniaNeural", "name": "Sonia", "gender": "F", "language": "en-GB"},
            ]

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        ok = bool(_key())
        return {"ok": ok, "message": "API key set" if ok else "AZURE_SPEECH_KEY missing",
                "latency_ms": round((time.time()-t0)*1000, 1)}

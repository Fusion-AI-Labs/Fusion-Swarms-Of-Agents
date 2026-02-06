"""AWS Polly — Cloud TTS via boto3."""

import asyncio
import logging
import os
import time
from typing import Any, Dict, List

from python.voice.providers import BaseTTSProvider, register_tts

logger = logging.getLogger("provider.aws_polly")


def _get_client():
    try:
        import boto3
        return boto3.client("polly",
            region_name=os.environ.get("AWS_DEFAULT_REGION", "us-east-1"),
            aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY"))
    except ImportError:
        raise RuntimeError("boto3 not installed. pip install boto3")


@register_tts
class AWSPollyTTS(BaseTTSProvider):
    provider_id = "aws_polly"
    provider_name = "AWS Polly"
    provider_type = "cloud"
    supports_streaming = True
    supports_ssml = True

    async def initialize(self) -> bool:
        try:
            self._client = _get_client()
            self._ready = True
        except Exception as e:
            logger.error(f"AWS Polly init: {e}"); self._ready = False
        return self._ready

    async def synthesize(self, text: str, voice: str = "Joanna", model: str = "neural",
                         output_format: str = "mp3", **kwargs) -> bytes:
        if not self._ready: await self.initialize()
        voice_id = self.config.get("sp_polly_voice", voice)
        engine = self.config.get("sp_polly_engine", model)
        fmt = {"wav": "pcm", "mp3": "mp3", "ogg": "ogg_vorbis"}.get(output_format, "mp3")
        rate = self.config.get("sp_polly_rate", "16000")

        params = {"Text": text, "OutputFormat": fmt, "VoiceId": voice_id, "Engine": engine}
        if fmt == "pcm": params["SampleRate"] = rate

        resp = await asyncio.to_thread(self._client.synthesize_speech, **params)
        audio_stream = resp.get("AudioStream")
        if audio_stream:
            return await asyncio.to_thread(audio_stream.read)
        return b""

    async def synthesize_stream(self, text: str, voice: str = "Joanna", **kwargs):
        if not self._ready: await self.initialize()
        voice_id = self.config.get("sp_polly_voice", voice)
        engine = self.config.get("sp_polly_engine", "neural")
        resp = await asyncio.to_thread(self._client.synthesize_speech,
            Text=text, OutputFormat="pcm", VoiceId=voice_id, Engine=engine, SampleRate="16000")
        stream = resp.get("AudioStream")
        if stream:
            while True:
                chunk = await asyncio.to_thread(stream.read, 4096)
                if not chunk: break
                yield chunk

    async def list_voices(self) -> List[Dict[str, Any]]:
        if not self._ready:
            try: await self.initialize()
            except: return []
        try:
            resp = await asyncio.to_thread(self._client.describe_voices, Engine="neural", LanguageCode="en-US")
            return [{"id": v["Id"], "name": v["Name"], "gender": v["Gender"], "language": v["LanguageCode"]}
                    for v in resp.get("Voices", [])]
        except:
            return [
                {"id": "Joanna", "name": "Joanna", "gender": "Female", "language": "en-US"},
                {"id": "Matthew", "name": "Matthew", "gender": "Male", "language": "en-US"},
                {"id": "Amy", "name": "Amy", "gender": "Female", "language": "en-GB"},
                {"id": "Brian", "name": "Brian", "gender": "Male", "language": "en-GB"},
            ]

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        try:
            client = _get_client()
            await asyncio.to_thread(client.describe_voices, MaxResults=1)
            return {"ok": True, "message": "Connected", "latency_ms": round((time.time()-t0)*1000, 1)}
        except Exception as e:
            return {"ok": False, "message": str(e), "latency_ms": 0}

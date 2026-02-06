"""AWS Transcribe — Cloud STT via boto3."""

import asyncio
import json
import logging
import os
import time
import uuid
from typing import Any, Dict

from python.voice.providers import BaseSTTProvider, register_stt

logger = logging.getLogger("provider.aws_transcribe")

try:
    import httpx
except ImportError:
    httpx = None


def _get_client(service="transcribe"):
    try:
        import boto3
        return boto3.client(service,
            region_name=os.environ.get("AWS_DEFAULT_REGION", "us-east-1"),
            aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY"))
    except ImportError:
        raise RuntimeError("boto3 not installed. pip install boto3")


@register_stt
class AWSTranscribeSTT(BaseSTTProvider):
    provider_id = "aws_transcribe"
    provider_name = "AWS Transcribe"
    provider_type = "cloud"
    supports_streaming = True

    async def initialize(self) -> bool:
        try:
            self._client = _get_client()
            self._s3 = _get_client("s3")
            self._ready = True
        except Exception as e:
            logger.error(f"AWS Transcribe init: {e}"); self._ready = False
        return self._ready

    async def transcribe(self, audio_data: bytes, audio_format: str = "wav",
                         language: str = "en-US", **kwargs) -> Dict[str, Any]:
        if not self._ready: await self.initialize()
        lang = self.config.get("sp_aws_stt_lang", language)
        bucket = self.config.get("sp_aws_bucket", "fusion-swarms-audio")
        model = self.config.get("sp_aws_stt_model", "")

        # Upload to S3
        key = f"transcribe/{uuid.uuid4().hex}.{audio_format}"
        await asyncio.to_thread(self._s3.put_object, Bucket=bucket, Key=key, Body=audio_data)
        s3_uri = f"s3://{bucket}/{key}"

        # Start transcription
        job_name = f"fs-{uuid.uuid4().hex[:12]}"
        media_fmt = {"wav": "wav", "mp3": "mp3", "ogg": "ogg", "flac": "flac", "webm": "webm"}.get(audio_format, "wav")
        params = {
            "TranscriptionJobName": job_name,
            "Media": {"MediaFileUri": s3_uri},
            "MediaFormat": media_fmt,
            "LanguageCode": lang,
        }
        if model: params["ModelSettings"] = {"LanguageModelName": model}

        await asyncio.to_thread(self._client.start_transcription_job, **params)

        # Poll for completion
        for _ in range(120):
            resp = await asyncio.to_thread(self._client.get_transcription_job, TranscriptionJobName=job_name)
            status = resp["TranscriptionJob"]["TranscriptionJobStatus"]
            if status == "COMPLETED":
                uri = resp["TranscriptionJob"]["Transcript"]["TranscriptFileUri"]
                async with httpx.AsyncClient(timeout=10) as c:
                    r = await c.get(uri)
                    data = r.json()
                items = data.get("results", {}).get("items", [])
                text = " ".join(i.get("alternatives", [{}])[0].get("content", "") for i in items if i.get("type") == "pronunciation")
                segs = [{"word": i["alternatives"][0]["content"],
                         "start": float(i.get("start_time", 0)),
                         "end": float(i.get("end_time", 0)),
                         "confidence": float(i["alternatives"][0].get("confidence", 0))}
                        for i in items if i.get("type") == "pronunciation"]
                # Cleanup
                try: await asyncio.to_thread(self._s3.delete_object, Bucket=bucket, Key=key)
                except: pass
                return {"text": text, "segments": segs, "language": lang, "duration": segs[-1]["end"] if segs else 0.0, "provider": self.provider_id}
            elif status == "FAILED":
                reason = resp["TranscriptionJob"].get("FailureReason", "unknown")
                raise RuntimeError(f"AWS Transcribe failed: {reason}")
            await asyncio.sleep(1)

        raise TimeoutError("AWS Transcribe timed out")

    async def transcribe_stream(self, audio_chunk: bytes, **kwargs) -> Dict[str, Any]:
        r = await self.transcribe(audio_chunk, **kwargs)
        return {"partial": r["text"], "is_final": True}

    async def health_check(self) -> Dict[str, Any]:
        t0 = time.time()
        try:
            client = _get_client()
            await asyncio.to_thread(client.list_transcription_jobs, MaxResults=1)
            return {"ok": True, "message": "Connected", "latency_ms": round((time.time()-t0)*1000, 1)}
        except Exception as e:
            return {"ok": False, "message": str(e), "latency_ms": 0}

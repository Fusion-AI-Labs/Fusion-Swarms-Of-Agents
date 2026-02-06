from python.helpers.api import ApiHandler, Request, Response

from python.helpers import runtime, settings, whisper

class Transcribe(ApiHandler):
    async def process(self, input: dict, request: Request) -> dict | Response:
        audio = input.get("audio")
        ctxid = input.get("ctxid", "")

        if ctxid:
            context = self.use_context(ctxid)

        # if not await whisper.is_downloaded():
        #     context.log.log(type="info", content="Whisper STT model is currently being initialized, please wait...")

        set = settings.get_settings()
        # Get audio format from request (default to webm for browser MediaRecorder)
        audio_format = input.get("format", "webm")
        result = await whisper.transcribe(set["stt_model_size"], audio, audio_format) # type: ignore
        return result

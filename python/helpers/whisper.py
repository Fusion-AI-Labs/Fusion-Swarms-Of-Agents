import base64
import warnings
import tempfile
import asyncio
import os
from python.helpers import runtime, rfc, settings, files
from python.helpers.print_style import PrintStyle
from python.helpers.notification import NotificationManager, NotificationType, NotificationPriority

# Suppress FutureWarning from torch.load
warnings.filterwarnings("ignore", category=FutureWarning)

# Whisper/faster-whisper imports are DEFERRED to avoid loading torch/MKL at
# module import time. torch + MKL causes SIGSEGV when accessed from multiple
# Python threads (werkzeug + DeferredTask). Loaded lazily on first use.
_use_faster_whisper = None  # None = not yet checked
FasterWhisperModel = None
whisper = None  # type: ignore

def _ensure_whisper_loaded():
    """Lazy-load whisper libraries on first actual use."""
    global _use_faster_whisper, FasterWhisperModel, whisper
    if _use_faster_whisper is not None:
        return  # Already loaded (or attempted)
    _use_faster_whisper = False
    try:
        from faster_whisper import WhisperModel as _FWM
        FasterWhisperModel = _FWM
        _use_faster_whisper = True
        PrintStyle.standard("faster-whisper available — using CTranslate2 engine (4x faster)")
    except ImportError:
        FasterWhisperModel = None
        try:
            import whisper as _w  # type: ignore
            whisper = _w
        except ImportError:
            whisper = None

_model = None
_model_name = ""
is_updating_model = False


async def preload(model_name: str):
    try:
        return await _preload(model_name)
    except Exception as e:
        raise e


async def _preload(model_name: str):
    global _model, _model_name, is_updating_model

    # Lazy-load whisper libraries (loads torch/MKL — safe in background thread)
    _ensure_whisper_loaded()

    while is_updating_model:
        await asyncio.sleep(0.1)

    try:
        is_updating_model = True
        if not _model or _model_name != model_name:
            NotificationManager.send_notification(
                NotificationType.INFO,
                NotificationPriority.NORMAL,
                "Loading Whisper model...",
                display_time=99,
                group="whisper-preload")

            if _use_faster_whisper:
                # faster-whisper: CTranslate2 engine, CUDA + float16
                device = "cuda"
                compute = "float16"
                try:
                    import torch
                    if not torch.cuda.is_available():
                        device = "cpu"
                        compute = "int8"
                except ImportError:
                    device = "cpu"
                    compute = "int8"

                PrintStyle.standard(f"Loading faster-whisper: {model_name} on {device} ({compute})")
                _model = FasterWhisperModel(
                    model_name,
                    device=device,
                    compute_type=compute,
                    download_root=files.get_abs_path("/tmp/models/whisper"),
                )
            else:
                if whisper is None:
                    raise RuntimeError("No whisper library available. Install faster-whisper or openai-whisper.")
                import torch
                device = "cuda" if torch.cuda.is_available() else "cpu"
                PrintStyle.standard(f"Loading standard whisper: {model_name} on {device}")
                _model = whisper.load_model(
                    name=model_name,
                    device=device,
                    download_root=files.get_abs_path("/tmp/models/whisper"),
                )

            _model_name = model_name
            NotificationManager.send_notification(
                NotificationType.INFO,
                NotificationPriority.NORMAL,
                "Whisper model loaded.",
                display_time=2,
                group="whisper-preload")
    finally:
        is_updating_model = False


async def is_downloading():
    return _is_downloading()


def _is_downloading():
    return is_updating_model


async def is_downloaded():
    try:
        return _is_downloaded()
    except Exception as e:
        raise e


def _is_downloaded():
    return _model is not None


async def transcribe(model_name: str, audio_bytes_b64: str, audio_format: str = "webm"):
    return await _transcribe(model_name, audio_bytes_b64, audio_format)


async def _transcribe(model_name: str, audio_bytes_b64: str, audio_format: str = "webm"):
    await _preload(model_name)

    audio_bytes = base64.b64decode(audio_bytes_b64)

    suffix = f".{audio_format}" if audio_format else ".webm"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as audio_file:
        audio_file.write(audio_bytes)
        temp_path = audio_file.name
    try:
        if _use_faster_whisper:
            # faster-whisper: ~4x faster, returns generator
            segments, info = _model.transcribe(
                temp_path,
                language="en",
                beam_size=5,
                vad_filter=True,  # skip silence segments
            )
            text_parts = [seg.text for seg in segments]
            return {
                "text": " ".join(text_parts).strip(),
                "language": info.language,
                "language_probability": info.language_probability,
            }
        else:
            # Standard whisper fallback
            import torch
            use_fp16 = torch.cuda.is_available() and next(_model.parameters()).is_cuda
            result = _model.transcribe(temp_path, fp16=use_fp16, language="en")
            return result
    finally:
        try:
            os.remove(temp_path)
        except Exception:
            pass

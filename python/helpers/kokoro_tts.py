# kokoro_tts.py

import base64
import io
import os
import warnings
import asyncio
import soundfile as sf
from python.helpers import runtime
from python.helpers.print_style import PrintStyle
from python.helpers.notification import NotificationManager, NotificationType, NotificationPriority

warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=UserWarning)

_pipeline = None
_pipeline_lang = "a"
_voice = "af_heart"
_speed = 1.1
is_updating_model = False
_load_failed = False  # cache import failure to avoid repeated crashes


# ---------------------------------------------------------------------------
# Female English Voice Profiles — switchable accents from around the world
# ---------------------------------------------------------------------------
# Kokoro lang_code determines accent: "a" = American, "b" = British
# Voice ID format: [lang][gender]_[name]
# For non-English lang codes (f=French, h=Hindi, i=Italian, e=Spanish,
# p=Portuguese), the voice speaks English with that language's accent.

VOICE_PROFILES = {
    # --- American English female voices ---
    "american-heart":    {"voice": "af_heart",   "lang": "a", "accent": "American",           "country": "USA",        "description": "Warm, expressive American female"},
    "american-bella":    {"voice": "af_bella",   "lang": "a", "accent": "American",           "country": "USA",        "description": "Smooth, confident American female"},
    "american-sarah":    {"voice": "af_sarah",   "lang": "a", "accent": "American",           "country": "USA",        "description": "Clear, friendly American female"},
    "american-nova":     {"voice": "af_nova",    "lang": "a", "accent": "American",           "country": "USA",        "description": "Bright, energetic American female"},
    "american-sky":      {"voice": "af_sky",     "lang": "a", "accent": "American",           "country": "USA",        "description": "Soft, gentle American female"},
    "american-jessica":  {"voice": "af_jessica", "lang": "a", "accent": "American",           "country": "USA",        "description": "Professional, polished American female"},
    "american-nicole":   {"voice": "af_nicole",  "lang": "a", "accent": "American",           "country": "USA",        "description": "Rich, warm American female"},
    "american-river":    {"voice": "af_river",   "lang": "a", "accent": "American",           "country": "USA",        "description": "Calm, flowing American female"},
    "american-alloy":    {"voice": "af_alloy",   "lang": "a", "accent": "American",           "country": "USA",        "description": "Balanced, versatile American female"},
    "american-aoede":    {"voice": "af_aoede",   "lang": "a", "accent": "American",           "country": "USA",        "description": "Musical, melodic American female"},
    "american-kore":     {"voice": "af_kore",    "lang": "a", "accent": "American",           "country": "USA",        "description": "Modern, youthful American female"},

    # --- British English female voices ---
    "british-emma":      {"voice": "bf_emma",      "lang": "b", "accent": "British",          "country": "England",    "description": "Classic, elegant British female"},
    "british-isabella":  {"voice": "bf_isabella",  "lang": "b", "accent": "British",          "country": "England",    "description": "Refined, sophisticated British female"},
    "british-alice":     {"voice": "bf_alice",     "lang": "b", "accent": "British",          "country": "England",    "description": "Bright, articulate British female"},
    "british-lily":      {"voice": "bf_lily",      "lang": "b", "accent": "British",          "country": "England",    "description": "Soft, charming British female"},

    # --- French-accented English female voice ---
    "french-siwis":      {"voice": "ff_siwis",     "lang": "f", "accent": "French",           "country": "France",     "description": "Elegant French-accented English female"},

    # --- Hindi-accented English female voices ---
    "indian-alpha":      {"voice": "hf_alpha",     "lang": "h", "accent": "Indian",           "country": "India",      "description": "Warm Indian-accented English female"},
    "indian-beta":       {"voice": "hf_beta",      "lang": "h", "accent": "Indian",           "country": "India",      "description": "Clear Indian-accented English female"},

    # --- Italian-accented English female voice ---
    "italian-sara":      {"voice": "if_sara",      "lang": "i", "accent": "Italian",          "country": "Italy",      "description": "Melodic Italian-accented English female"},

    # --- Spanish-accented English female voice ---
    "spanish-dalia":     {"voice": "ef_dalia",     "lang": "e", "accent": "Spanish",          "country": "Spain",      "description": "Vibrant Spanish-accented English female"},

    # --- Brazilian Portuguese-accented English female voice ---
    "brazilian-dora":    {"voice": "pf_dora",      "lang": "p", "accent": "Brazilian",        "country": "Brazil",     "description": "Lively Brazilian-accented English female"},

    # --- Japanese-accented English female voices ---
    "japanese-alpha":    {"voice": "jf_alpha",      "lang": "j", "accent": "Japanese",        "country": "Japan",      "description": "Gentle Japanese-accented English female"},
    "japanese-gongitsune": {"voice": "jf_gongitsune", "lang": "j", "accent": "Japanese",      "country": "Japan",      "description": "Soft Japanese-accented English female"},

    # --- Chinese-accented English female voices ---
    "chinese-xiaobei":   {"voice": "zf_xiaobei",   "lang": "z", "accent": "Chinese",         "country": "China",      "description": "Bright Chinese-accented English female"},
    "chinese-xiaoni":    {"voice": "zf_xiaoni",    "lang": "z", "accent": "Chinese",          "country": "China",      "description": "Warm Chinese-accented English female"},
    "chinese-xiaoxuan":  {"voice": "zf_xiaoxuan",  "lang": "z", "accent": "Chinese",          "country": "China",      "description": "Clear Chinese-accented English female"},
    "chinese-yunxi":     {"voice": "zf_yunxi",     "lang": "z", "accent": "Chinese",          "country": "China",      "description": "Smooth Chinese-accented English female"},
}

# Default voice
DEFAULT_VOICE_PROFILE = "american-heart"


def list_voices():
    """List all available female English voice profiles."""
    return {
        name: {
            "accent": p["accent"],
            "country": p["country"],
            "description": p["description"],
            "voice_id": p["voice"],
        }
        for name, p in VOICE_PROFILES.items()
    }


def list_voices_by_accent():
    """Group available voices by accent/country."""
    groups = {}
    for name, p in VOICE_PROFILES.items():
        accent = p["accent"]
        if accent not in groups:
            groups[accent] = []
        groups[accent].append({
            "name": name,
            "country": p["country"],
            "description": p["description"],
        })
    return groups


def get_current_voice():
    """Get the currently active voice profile name and details."""
    for name, p in VOICE_PROFILES.items():
        if p["voice"] == _voice:
            return {"profile": name, **p}
    return {"profile": "custom", "voice": _voice, "lang": _pipeline_lang}


def set_voice(profile_name: str) -> dict:
    """Switch to a different voice profile by name.

    Args:
        profile_name: Name like 'british-emma', 'french-siwis', etc.

    Returns:
        Dict with the new active profile details.
    """
    global _voice, _pipeline, _pipeline_lang

    profile = VOICE_PROFILES.get(profile_name)
    if not profile:
        return {"error": f"Unknown voice profile: {profile_name}",
                "available": list(VOICE_PROFILES.keys())}

    new_lang = profile["lang"]
    _voice = profile["voice"]

    # If language code changed, we need to reload the pipeline
    if new_lang != _pipeline_lang:
        _pipeline_lang = new_lang
        _pipeline = None  # Force reload on next synthesis

    return {
        "profile": profile_name,
        "voice": _voice,
        "accent": profile["accent"],
        "country": profile["country"],
        "description": profile["description"],
        "lang_code": _pipeline_lang,
    }


async def preload():
    try:
        # return await runtime.call_development_function(_preload)
        return await _preload()
    except Exception as e:
        # if not runtime.is_development():
        raise e
        # Fallback to direct execution if RFC fails in development
        # PrintStyle.standard("RFC failed, falling back to direct execution...")
        # return await _preload()


async def _preload():
    global _pipeline, is_updating_model, _load_failed

    # If a previous import crashed (e.g. torch circular import), don't retry
    if _load_failed:
        raise RuntimeError("Kokoro TTS previously failed to load (torch import error). Restart the backend to retry.")

    while is_updating_model:
        await asyncio.sleep(0.1)

    try:
        is_updating_model = True
        if not _pipeline:
            NotificationManager.send_notification(
                NotificationType.INFO,
                NotificationPriority.NORMAL,
                "Loading Kokoro TTS model...",
                display_time=99,
                group="kokoro-preload")
            PrintStyle.standard("Loading Kokoro TTS model...")
            from kokoro import KPipeline
            _pipeline = KPipeline(lang_code=_pipeline_lang, repo_id="hexgrad/Kokoro-82M")
            NotificationManager.send_notification(
                NotificationType.INFO,
                NotificationPriority.NORMAL,
                "Kokoro TTS model loaded.",
                display_time=2,
                group="kokoro-preload")
    except ImportError as e:
        _load_failed = True
        PrintStyle.error(f"Kokoro TTS import failed (will not retry): {e}")
        raise
    finally:
        is_updating_model = False


async def is_downloading():
    try:
        # return await runtime.call_development_function(_is_downloading)
        return _is_downloading()
    except Exception as e:
        # if not runtime.is_development():
        raise e
        # Fallback to direct execution if RFC fails in development
        # return _is_downloading()


def _is_downloading():
    return is_updating_model

async def is_downloaded():
    try:
        # return await runtime.call_development_function(_is_downloaded)
        return _is_downloaded()
    except Exception as e:
        # if not runtime.is_development():
        raise e
        # Fallback to direct execution if RFC fails in development
        # return _is_downloaded()

def _is_downloaded():
    return _pipeline is not None


async def synthesize_sentences(sentences: list[str]):
    """Generate audio for multiple sentences and return concatenated base64 audio"""
    try:
        # return await runtime.call_development_function(_synthesize_sentences, sentences)
        return await _synthesize_sentences(sentences)
    except Exception as e:
        # if not runtime.is_development():
        raise e
        # Fallback to direct execution if RFC fails in development
        # return await _synthesize_sentences(sentences)


async def _synthesize_sentences(sentences: list[str]):
    await _preload()

    combined_audio = []

    try:
        for sentence in sentences:
            if sentence.strip():
                segments = _pipeline(sentence.strip(), voice=_voice, speed=_speed) # type: ignore
                segment_list = list(segments)

                for segment in segment_list:
                    audio_tensor = segment.audio
                    audio_numpy = audio_tensor.detach().cpu().numpy() # type: ignore
                    combined_audio.extend(audio_numpy)

        # Convert combined audio to bytes
        buffer = io.BytesIO()
        sf.write(buffer, combined_audio, 24000, format="WAV")
        audio_bytes = buffer.getvalue()

        # Return base64 encoded audio
        return base64.b64encode(audio_bytes).decode("utf-8")

    except Exception as e:
        PrintStyle.error(f"Error in Kokoro TTS synthesis: {e}")
        raise    
def is_available() -> bool:
    """Check if Kokoro TTS is available (model loaded or loadable)."""
    if _pipeline is not None:
        return True
    if _load_failed:
        return False
    # Check if the kokoro package is importable
    try:
        import kokoro  # noqa: F401
        return True
    except ImportError:
        return False


def synthesize_bytes(text: str, voice: str = None, speed: float = None) -> bytes:
    """Synchronous: synthesize text and return raw WAV bytes (not base64)."""
    audio_b64 = asyncio.run(synthesize_sentences([text]))
    return base64.b64decode(audio_b64)


def speak(text):
    """Synchronous wrapper for speaking text (used by TextToSpeech class)"""
    return asyncio.run(synthesize_sentences([text]))

def synthesize(text, path):
    """Synchronous wrapper for synthesizing to file (used by TextToSpeech class)"""
    audio_b64 = asyncio.run(synthesize_sentences([text]))
    import base64
    with open(path, 'wb') as f:
        f.write(base64.b64decode(audio_b64))
    return os.path.exists(path)

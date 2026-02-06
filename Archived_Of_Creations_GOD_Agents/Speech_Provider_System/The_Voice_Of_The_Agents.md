# Volume 2: The Voice Of The Agents

**Archive:** Archived_Of_Creations_GOD_Agents
**Date:** 2026-02-05
**Author:** Claude Opus 4.6 (Assistant Supervisor)
**Subject:** Complete Speech Provider System — 29 Providers, Backend + Frontend + API

---

## Chapter 1: Overview

The Speech Provider System gives the GOD Agents network a **voice**. It is a modular, provider-per-file architecture that supports 29 TTS and STT providers — both local (GPU/CPU) and cloud — all with real API integration, not stubs.

### Design Principles

1. **One provider, one file** — Each provider lives in its own Python module under `python/voice/providers/`
2. **Self-registration** — Providers register themselves via `@register_tts` and `@register_stt` decorators
3. **Auto-discovery** — `pkgutil.iter_modules()` imports all provider files on first use
4. **Real API calls** — Every provider makes actual API calls to its service (httpx for cloud, native libraries for local)
5. **Uniform interface** — All providers implement `BaseSTTProvider.transcribe()` or `BaseTTSProvider.synthesize()`
6. **Config-driven** — All settings flow from frontend → settings store → provider `config` dict

### Provider Ranking (by latency)

**Local-first** (lowest latency):
1. NVIDIA Riva — GPU-accelerated gRPC streaming (~10ms)
2. faster-whisper — CTranslate2 optimized (~50ms)
3. Vosk — Lightweight CPU (~100ms)
4. Kokoro / Piper / Festival — Local neural/classic TTS

**Cloud-last** (highest quality):
1. xAI Grok — Realtime WebSocket voice agent (DEFAULT)
2. OpenAI — Whisper API + TTS
3. Deepgram — Nova-2 streaming
4. ElevenLabs — Premium voice cloning
5. Azure / Google / AWS — Enterprise scale

---

## Chapter 2: Architecture

### Base Classes (`python/voice/providers/__init__.py`)

```python
class BaseSTTProvider(abc.ABC):
    provider_id: str        # Unique ID (e.g., "faster_whisper")
    provider_name: str      # Display name (e.g., "faster-whisper")
    provider_type: str      # "local" or "cloud"
    supports_streaming: bool
    supports_batch: bool

    async def initialize() -> bool
    async def transcribe(audio_data, audio_format, language, **kwargs) -> dict
    async def transcribe_stream(audio_chunk, **kwargs) -> dict
    async def health_check() -> dict

class BaseTTSProvider(abc.ABC):
    provider_id: str
    provider_name: str
    provider_type: str
    supports_streaming: bool
    supports_ssml: bool

    async def initialize() -> bool
    async def synthesize(text, voice, model, output_format, **kwargs) -> bytes
    async def synthesize_stream(text, voice, **kwargs) -> AsyncGenerator[bytes]
    async def list_voices() -> list[dict]
    async def health_check() -> dict
```

### Registry Functions

```python
@register_stt          # Decorator to register STT provider class
@register_tts          # Decorator to register TTS provider class
get_stt_provider(id)   # Get or create STT provider instance
get_tts_provider(id)   # Get or create TTS provider instance
list_stt_providers()   # All registered STT providers with metadata
list_tts_providers()   # All registered TTS providers with metadata
discover_providers()   # Auto-import all provider modules
reset_provider(id)     # Clear cached instance
```

### Return Formats

**STT transcribe():**
```json
{
  "text": "transcribed text",
  "segments": [{"start": 0.0, "end": 1.5, "text": "word", "confidence": 0.95}],
  "language": "en",
  "duration": 5.2,
  "provider": "faster_whisper"
}
```

**TTS synthesize():** Raw `bytes` (WAV, MP3, OGG, PCM depending on `output_format` param)

**Health check():**
```json
{"ok": true, "message": "Connected", "latency_ms": 12.5}
```

---

## Chapter 3: Provider Catalog

### 3.1 Local STT Providers

#### NVIDIA Riva (`nvidia_riva`)
- **File:** `nvidia_riva.py` (combined TTS + STT)
- **Library:** `nvidia-riva-client` (gRPC)
- **GPU:** Required
- **Streaming:** Yes (bidirectional gRPC)
- **Models:** Conformer-CTC Large, Citrinet-1024, Jasper 10x5
- **Config:** `sp_riva_server` (gRPC URL), `sp_riva_ssl`, `sp_riva_lang`, `sp_riva_stt_model`

#### faster-whisper (`faster_whisper`)
- **File:** `faster_whisper_provider.py`
- **Library:** `faster-whisper` (CTranslate2)
- **GPU/CPU:** Both (CUDA float16, CPU int8)
- **Streaming:** Yes (chunk-based)
- **Models:** tiny → large-v3, distil-large-v2/v3 (12 sizes)
- **Config:** `sp_fw_model`, `sp_fw_compute`, `sp_fw_device`, `sp_fw_beam`, `sp_fw_vad`, `sp_fw_word_ts`, `sp_fw_lang`

#### Vosk (`vosk`)
- **File:** `vosk_provider.py`
- **Library:** `vosk`
- **GPU:** Not needed (CPU-only, ~50MB models)
- **Streaming:** Yes (KaldiRecognizer)
- **Models:** Small EN-US (40MB) → GigaSpeech (2.3GB), 20+ languages
- **Config:** `sp_vosk_path`, `sp_vosk_model`, `sp_vosk_rate`, `sp_vosk_spk`

#### OpenAI Whisper Local (`whisper`)
- **File:** `whisper_local.py`
- **Library:** `openai-whisper`
- **GPU/CPU:** Both
- **Models:** tiny → large-v3 (7 sizes)
- **Config:** `stt_model_size` (backwards-compatible), `sp_whisper_lang`, `sp_whisper_task`

#### Kaldi (`kaldi`)
- **File:** `kaldi_provider.py`
- **Library:** `vosk` (Kaldi-compatible) or WebSocket server
- **Modes:** WebSocket server, offline scripts, vosk_compat fallback
- **Config:** `sp_kaldi_server`, `sp_kaldi_model`, `sp_kaldi_rate`

### 3.2 Local TTS Providers

#### NVIDIA Riva TTS (`nvidia_riva`)
- Same file as STT — `nvidia_riva.py`
- **Models:** FastPitch + HiFi-GAN, RadTTS
- **Streaming:** Yes (online synthesis)
- **Config:** `sp_riva_tts_model`, `sp_riva_voice`

#### Piper (`piper`)
- **File:** `piper_provider.py`
- **Binary:** `piper` CLI or `piper-tts` Python package
- **Streaming:** Yes (--output-raw pipe)
- **Voices:** Lessac, Amy, Ryan, Alan, Thorsten, Siwis (ONNX models)
- **Config:** `sp_piper_bin`, `sp_piper_model`, `sp_piper_speaker`, `sp_piper_rate`

#### Coqui TTS (`coqui`)
- **File:** `coqui_provider.py`
- **Library:** `TTS` (coqui-tts)
- **GPU:** Supported
- **Features:** Voice cloning, multi-speaker, multi-language
- **Config:** `sp_coqui_model`, `sp_coqui_gpu`, `sp_coqui_speaker`, `sp_coqui_speaker_wav`, `sp_coqui_lang`

#### Kokoro (`kokoro`)
- **File:** `kokoro_provider.py`
- **Library:** Built-in `python.helpers.kokoro_tts`
- **Voices:** Heart, Bella, Michael, Emma (accented)
- **Config:** `tts_kokoro` (backwards-compatible), `sp_kokoro_speed`

#### MaryTTS (`marytts`)
- **File:** `marytts_provider.py`
- **Server:** Java-based HTTP API (port 59125)
- **SSML:** Supported
- **Config:** `sp_mary_server`, `sp_mary_locale`, `sp_mary_voice`

#### Festival (`festival`)
- **File:** `festival_provider.py`
- **Binary:** `text2wave` CLI
- **Voices:** KAL Diphone, RAB Diphone, CMU Arctic voices
- **Config:** `sp_festival_voice`

### 3.3 Cloud TTS Providers

#### xAI Grok (`xai`) — DEFAULT
- **File:** `xai_provider.py` (TTS + STT combined)
- **API:** `https://api.x.ai/v1/audio/speech` / `transcriptions`
- **Streaming:** Yes (PCM stream)
- **Voices:** Ara (F), Rex (M), Sal (N), Eve (F), Leo (M)
- **Env:** `XAI_API_KEY`
- **Config:** `xai_voice`, `sp_xai_tts_model`, `sp_xai_stt_model`

#### OpenAI TTS (`openai_tts`)
- **File:** `openai_tts_provider.py`
- **API:** `https://api.openai.com/v1/audio/speech`
- **Streaming:** Yes
- **Voices:** alloy, echo, fable, onyx, nova, shimmer, ash, coral, sage
- **Env:** `OPENAI_API_KEY`
- **Config:** `openai_voice`, `sp_openai_tts_model`, `sp_openai_tts_speed`, `sp_openai_tts_format`

#### ElevenLabs (`elevenlabs`)
- **File:** `elevenlabs_provider.py`
- **API:** `https://api.elevenlabs.io/v1/text-to-speech`
- **Streaming:** Yes
- **Features:** Voice cloning, multilingual v2, style control
- **Env:** `ELEVENLABS_API_KEY`
- **Config:** `elevenlabs_voice_id`, `sp_el_model`, `sp_el_stability`, `sp_el_similarity`, `sp_el_style`, `sp_el_format`

#### Deepgram Aura TTS (`deepgram_tts`)
- **File:** `deepgram_tts_provider.py`
- **API:** `https://api.deepgram.com/v1/speak`
- **Streaming:** Yes
- **Voices:** Asteria, Luna, Stella, Orion, Arcas, Perseus, etc. (12 voices)
- **Env:** `DEEPGRAM_API_KEY`

#### Azure TTS (`azure_tts`)
- **File:** `azure_tts_provider.py`
- **API:** Azure Cognitive Services REST
- **SSML:** Full support (styles, prosody)
- **Voices:** 400+ neural voices (Jenny, Guy, Aria, Sonia, etc.)
- **Env:** `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION`

#### Google Cloud TTS (`google_tts`)
- **File:** `google_tts_provider.py`
- **API:** `https://texttospeech.googleapis.com/v1`
- **SSML:** Supported
- **Voices:** Neural2, Studio, WaveNet
- **Env:** `GOOGLE_API_KEY`

#### AWS Polly (`aws_polly`)
- **File:** `aws_polly_provider.py`
- **Library:** `boto3`
- **Engines:** Neural, Standard
- **Voices:** Joanna, Matthew, Amy, Brian, etc.
- **Env:** `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION`

#### Play.ht (`playht`)
- **File:** `playht_provider.py`
- **API:** `https://api.play.ht/api/v2`
- **Streaming:** Yes
- **Env:** `PLAYHT_API_KEY`, `PLAYHT_USER_ID`

#### Murf.ai (`murf`)
- **File:** `murf_provider.py`
- **API:** `https://api.murf.ai/v1`
- **Features:** Styles (Conversational, etc.), rate/pitch control
- **Env:** `MURF_API_KEY`

#### WellSaid Labs (`wellsaid`)
- **File:** `wellsaid_provider.py`
- **API:** `https://api.wellsaidlabs.com/v1`
- **Streaming:** Yes
- **Env:** `WELLSAID_API_KEY`

#### Resemble.ai (`resemble`)
- **File:** `resemble_provider.py`
- **API:** `https://app.resemble.ai/api/v2`
- **Features:** Voice cloning, streaming, SSML
- **Env:** `RESEMBLE_API_KEY`

### 3.4 Cloud STT Providers

#### xAI Grok STT (`xai`) — DEFAULT
- Same file as TTS — see above

#### OpenAI Whisper API (`openai_stt`)
- **File:** `openai_stt_provider.py`
- **API:** `https://api.openai.com/v1/audio/transcriptions`
- **Model:** whisper-1
- **Env:** `OPENAI_API_KEY`

#### Deepgram STT (`deepgram_stt`)
- **File:** `deepgram_stt_provider.py`
- **API:** `https://api.deepgram.com/v1/listen`
- **Model:** Nova-2
- **Features:** Smart formatting, diarization, punctuation
- **Env:** `DEEPGRAM_API_KEY`

#### AssemblyAI (`assemblyai`)
- **File:** `assemblyai_provider.py`
- **API:** `https://api.assemblyai.com/v2`
- **Features:** Upload → async transcription, sentiment analysis, diarization
- **Env:** `ASSEMBLYAI_API_KEY`

#### Azure STT (`azure_stt`)
- **File:** `azure_stt_provider.py`
- **API:** Azure Cognitive Services REST
- **Modes:** conversation, dictation, interactive
- **Env:** `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION`

#### Google Cloud STT (`google_stt`)
- **File:** `google_stt_provider.py`
- **API:** `https://speech.googleapis.com/v1`
- **Models:** latest_long, enhanced
- **Features:** Diarization, word timestamps, auto-punctuation
- **Env:** `GOOGLE_API_KEY`

#### AWS Transcribe (`aws_transcribe`)
- **File:** `aws_transcribe_provider.py`
- **Library:** `boto3`
- **Flow:** Upload to S3 → start job → poll → get transcript
- **Env:** `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`

#### Speechmatics (`speechmatics`)
- **File:** `speechmatics_provider.py`
- **API:** `https://asr.api.speechmatics.com/v2`
- **Features:** Enhanced model, entity detection, diarization
- **Env:** `SPEECHMATICS_API_KEY`

#### Rev.ai (`rev_ai`)
- **File:** `rev_ai_provider.py`
- **API:** `https://api.rev.ai/speechtotext/v1`
- **Features:** Human-level accuracy, diarization, custom vocabulary
- **Env:** `REVAI_API_KEY`

---

## Chapter 4: API Reference

### Base URL: `/api/speech/providers`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | List all TTS + STT providers |
| GET | `/tts` | List TTS providers only |
| GET | `/stt` | List STT providers only |
| GET | `/health` | Health check all providers |
| GET | `/<id>/health` | Health check single provider |
| POST | `/<id>/init` | Initialize with config `{"config": {...}}` |
| POST | `/<id>/reset` | Reset provider instance |
| POST | `/<id>/synthesize` | TTS: `{"text", "voice", "model", "format"}` → audio bytes |
| POST | `/<id>/synthesize/json` | TTS: same → `{"audio": base64, "latency_ms"}` |
| GET | `/<id>/voices` | List available voices |
| POST | `/<id>/transcribe` | STT: `{"audio": base64, "format", "language"}` → `{"text", "segments"}` |
| POST | `/<id>/transcribe/stream` | Streaming STT chunk → `{"partial", "is_final"}` |

### Auto-Registration

The API file `python/api/speech_providers_v1.py` exports `register_speech_provider_routes(app)`.
It is auto-discovered by `python/extensions/message_loop_start/_10_register_late_routes.py` which scans all `*_v1.py` files in `python/api/` and calls any `register_*_routes` function.

---

## Chapter 5: Frontend

### Settings → Speech Tab (`webui/components/settings/agent/speech.html`)

**1144 lines**, data-driven Alpine.js component with:

- **Main view** (`view === 'main'`):
  - Two dropdown multi-select containers: "Primary TTS Provider" and "Primary STT Provider"
  - Each shows all providers with checkboxes, type badges (LOCAL/CLOUD), GPU/CPU indicators
  - Chevron button → navigates to provider detail page
  - Common settings: auto-play, speech rate, auto-detect language

- **Detail view** (`view === provider_id`):
  - Back button → returns to main
  - Provider header with name, type badge, description
  - Feature pills (scrollable row)
  - Model cards (TTS models, STT models)
  - Voice cards with gender badges
  - Dynamic configuration fields (text, password, number, select, toggle, range)
  - All fields bind to `$store.settingsStore.settings[key]`

- **Data structure**: `allProviders` array of 29 provider objects with:
  ```javascript
  {id, name, tts, stt, type, icon, def, desc, longDesc,
   features[], gpu, cpu, ttsModels[], sttModels[], voices[],
   ttsModelKey, sttModelKey, voiceKey, fields[]}
  ```

---

## Chapter 6: Environment Variables Reference

| Variable | Providers | Required |
|----------|-----------|----------|
| `XAI_API_KEY` | xAI Grok (TTS+STT) | Yes (for cloud default) |
| `OPENAI_API_KEY` | OpenAI TTS, OpenAI STT | Yes |
| `ELEVENLABS_API_KEY` | ElevenLabs | Yes |
| `DEEPGRAM_API_KEY` | Deepgram TTS, Deepgram STT | Yes |
| `ASSEMBLYAI_API_KEY` | AssemblyAI | Yes |
| `AZURE_SPEECH_KEY` | Azure TTS, Azure STT | Yes |
| `AZURE_SPEECH_REGION` | Azure TTS, Azure STT | Yes (default: eastus) |
| `GOOGLE_API_KEY` | Google TTS, Google STT | Yes |
| `AWS_ACCESS_KEY_ID` | AWS Polly, AWS Transcribe | Yes |
| `AWS_SECRET_ACCESS_KEY` | AWS Polly, AWS Transcribe | Yes |
| `AWS_DEFAULT_REGION` | AWS Polly, AWS Transcribe | Default: us-east-1 |
| `PLAYHT_API_KEY` | Play.ht | Yes |
| `PLAYHT_USER_ID` | Play.ht | Yes |
| `MURF_API_KEY` | Murf.ai | Yes |
| `WELLSAID_API_KEY` | WellSaid Labs | Yes |
| `RESEMBLE_API_KEY` | Resemble.ai | Yes |
| `SPEECHMATICS_API_KEY` | Speechmatics | Yes |
| `REVAI_API_KEY` | Rev.ai | Yes |

Local providers require no API keys — install the library and configure the model path.

---

## Chapter 7: Installation Requirements

### Local Provider Dependencies

```bash
# NVIDIA Riva (requires NVIDIA GPU + Riva container)
pip install nvidia-riva-client

# faster-whisper (GPU recommended)
pip install faster-whisper

# Vosk (CPU-only, lightweight)
pip install vosk

# Whisper (original, GPU recommended)
pip install openai-whisper

# Piper (binary or Python)
pip install piper-tts
# OR download piper binary from https://github.com/rhasspy/piper/releases

# Coqui TTS (GPU recommended)
pip install TTS

# Kokoro (built-in, no extra install)

# MaryTTS (Java server — run separately)
# docker run -p 59125:59125 synesthesiam/opentts

# Festival
# pacman -S festival (Arch) / apt install festival (Debian)
```

### Cloud Provider Dependencies

```bash
# All cloud providers use httpx (likely already installed)
pip install httpx

# AWS providers need boto3
pip install boto3
```

---

## Appendix A: File Listing

```
python/voice/providers/__init__.py             (8.4 KB)  Base classes + registry
python/voice/providers/nvidia_riva.py          (4.8 KB)  NVIDIA Riva TTS+STT
python/voice/providers/faster_whisper_provider.py (3.2 KB)  faster-whisper STT
python/voice/providers/vosk_provider.py        (3.6 KB)  Vosk STT
python/voice/providers/whisper_local.py        (2.4 KB)  Whisper local STT
python/voice/providers/kaldi_provider.py       (3.8 KB)  Kaldi STT
python/voice/providers/piper_provider.py       (3.5 KB)  Piper TTS
python/voice/providers/coqui_provider.py       (2.8 KB)  Coqui TTS
python/voice/providers/kokoro_provider.py      (2.6 KB)  Kokoro TTS
python/voice/providers/marytts_provider.py     (2.8 KB)  MaryTTS
python/voice/providers/festival_provider.py    (2.4 KB)  Festival TTS
python/voice/providers/xai_provider.py         (3.8 KB)  xAI Grok TTS+STT
python/voice/providers/openai_tts_provider.py  (3.0 KB)  OpenAI TTS
python/voice/providers/openai_stt_provider.py  (2.8 KB)  OpenAI STT
python/voice/providers/elevenlabs_provider.py  (3.6 KB)  ElevenLabs TTS
python/voice/providers/deepgram_stt_provider.py (3.2 KB)  Deepgram STT
python/voice/providers/deepgram_tts_provider.py (2.8 KB)  Deepgram Aura TTS
python/voice/providers/assemblyai_provider.py  (3.4 KB)  AssemblyAI STT
python/voice/providers/azure_tts_provider.py   (3.8 KB)  Azure TTS
python/voice/providers/azure_stt_provider.py   (3.0 KB)  Azure STT
python/voice/providers/google_tts_provider.py  (2.8 KB)  Google Cloud TTS
python/voice/providers/google_stt_provider.py  (3.4 KB)  Google Cloud STT
python/voice/providers/aws_polly_provider.py   (3.2 KB)  AWS Polly TTS
python/voice/providers/aws_transcribe_provider.py (4.0 KB)  AWS Transcribe STT
python/voice/providers/playht_provider.py      (2.8 KB)  Play.ht TTS
python/voice/providers/murf_provider.py        (2.6 KB)  Murf.ai TTS
python/voice/providers/wellsaid_provider.py    (2.4 KB)  WellSaid Labs TTS
python/voice/providers/resemble_provider.py    (3.0 KB)  Resemble.ai TTS
python/voice/providers/speechmatics_provider.py (3.6 KB)  Speechmatics STT
python/voice/providers/rev_ai_provider.py      (3.4 KB)  Rev.ai STT
python/api/speech_providers_v1.py              (8.0 KB)  API router (12 endpoints)
webui/components/settings/agent/speech.html    (38 KB)   Frontend settings tab
```

**Total: 31 files, ~120 KB of code**

---

*Volume 2 established: 2026-02-05 | By authority of the Creator | Maintained by: Archivist Agents*

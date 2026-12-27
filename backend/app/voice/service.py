"""Voice services: Local Faster-Whisper STT & Piper TTS, plus optional OpenAI fallback."""

from functools import lru_cache
import io
import os
from pathlib import Path
import tempfile
from typing import Optional, Protocol
import wave
from openai import OpenAI

from app.core.config import get_settings

ALLOWED_AUDIO_EXTENSIONS = {".webm", ".wav", ".mp3", ".m4a", ".ogg", ".mp4", ".mpeg"}
MAX_AUDIO_BYTES = 25 * 1024 * 1024  # 25 MB limit


class InvalidAudioError(ValueError):
    """Raised when uploaded audio is empty, oversized, or unsupported."""


class VoiceService(Protocol):
    """Protocol for STT and TTS voice services."""

    media_type: str

    def transcribe(self, audio_bytes: bytes, filename: str) -> str:
        """Convert audio bytes into a text transcript."""
        ...

    def synthesize(self, text: str) -> bytes:
        """Convert text into synthesized audio bytes."""
        ...


def validate_audio_bytes(audio_bytes: bytes, filename: str) -> None:
    """Validate non-empty audio bytes, size limit, and file extension."""
    if not audio_bytes:
        raise InvalidAudioError("Uploaded audio file is empty.")
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        raise InvalidAudioError("Uploaded audio file exceeds the 25 MB limit.")
    ext = Path(filename or "audio.webm").suffix.lower()
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise InvalidAudioError(
            f"Unsupported audio format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_AUDIO_EXTENSIONS))}."
        )


@lru_cache(maxsize=2)
def _load_whisper_model(model_size: str, cache_dir: str):
    """Load and cache Faster-Whisper model in memory."""
    from faster_whisper import WhisperModel

    whisper_dir = Path(cache_dir) / "whisper"
    whisper_dir.mkdir(parents=True, exist_ok=True)
    return WhisperModel(
        model_size,
        device="cpu",
        compute_type="int8",
        download_root=str(whisper_dir),
    )


@lru_cache(maxsize=2)
def _load_piper_voice(voice_name: str, cache_dir: str):
    """Load and cache Piper ONNX voice model, downloading once if missing."""
    try:
        from piper_tts import PiperVoice
        from piper_tts.download_voices import download_voice
    except ImportError:
        from piper import PiperVoice
        from piper.download_voices import download_voice

    piper_dir = Path(cache_dir) / "piper"
    piper_dir.mkdir(parents=True, exist_ok=True)
    onnx_path = piper_dir / f"{voice_name}.onnx"
    json_path = piper_dir / f"{voice_name}.onnx.json"

    if not onnx_path.exists() or not json_path.exists():
        download_voice(voice_name, piper_dir)

    return PiperVoice.load(str(onnx_path))


def _decode_audio_to_16k_mono(file_path: str):
    """Decode any supported audio container to 16kHz mono float32 numpy array via PyAV."""
    import av
    import numpy as np

    resampler = av.audio.resampler.AudioResampler(
        format="fltp", layout="mono", rate=16000
    )
    chunks = []
    with av.open(file_path, mode="r") as container:
        for frame in container.decode(audio=0):
            for resampled in resampler.resample(frame):
                arr = resampled.to_ndarray()
                chunks.append(arr.reshape(-1))
        for resampled in resampler.resample(None):
            arr = resampled.to_ndarray()
            chunks.append(arr.reshape(-1))

    if not chunks:
        raise InvalidAudioError("Audio stream contains no decodable frames.")
    return np.concatenate(chunks).astype(np.float32)


class LocalVoiceService:
    """Local offline-capable Voice service using Faster-Whisper (STT) and Piper (TTS)."""

    media_type: str = "audio/wav"

    def __init__(
        self,
        whisper_model_size: Optional[str] = None,
        piper_voice_model: Optional[str] = None,
        cache_dir: Optional[str] = None,
    ) -> None:
        settings = get_settings()
        self.whisper_model_size = whisper_model_size or settings.whisper_model_size
        self.piper_voice_model = piper_voice_model or settings.piper_voice_model
        self.cache_dir = cache_dir or settings.model_cache_dir

    def transcribe(self, audio_bytes: bytes, filename: str = "recording.webm") -> str:
        """Transcribe audio bytes locally using Faster-Whisper."""
        validate_audio_bytes(audio_bytes, filename)
        ext = Path(filename or "audio.webm").suffix.lower() or ".webm"
        model = _load_whisper_model(self.whisper_model_size, self.cache_dir)

        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
                tmp.write(audio_bytes)
                tmp_path = tmp.name

            audio_16k = _decode_audio_to_16k_mono(tmp_path)
            segments, _ = model.transcribe(audio_16k, beam_size=1, vad_filter=False)
            transcript = " ".join(seg.text.strip() for seg in segments).strip()
        finally:
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)

        if not transcript:
            raise InvalidAudioError("Could not transcribe any speech from the audio.")
        return transcript

    def synthesize(self, text: str) -> bytes:
        """Synthesize text to WAV audio bytes locally using Piper TTS."""
        cleaned = (text or "").strip()
        if not cleaned:
            raise ValueError("Text for speech synthesis cannot be empty.")

        voice = _load_piper_voice(self.piper_voice_model, self.cache_dir)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wav_file:
            voice.synthesize_wav(cleaned[:4000], wav_file)
        return buf.getvalue()


class OpenAIVoiceService:
    """Optional Voice service backed by OpenAI Audio APIs."""

    media_type: str = "audio/mpeg"

    def __init__(
        self,
        api_key: Optional[str] = None,
        stt_model: Optional[str] = None,
        tts_model: Optional[str] = None,
        tts_voice: Optional[str] = None,
        timeout: Optional[int] = None,
    ) -> None:
        settings = get_settings()
        resolved_key = api_key if api_key is not None else settings.openai_api_key
        if not resolved_key or resolved_key.startswith("sk-your-"):
            raise RuntimeError(
                "OPENAI_API_KEY is not configured. Use local voice or set OPENAI_API_KEY."
            )
        self.stt_model = stt_model or settings.openai_stt_model
        self.tts_model = tts_model or settings.openai_tts_model
        self.tts_voice = tts_voice or settings.openai_tts_voice
        self.client = OpenAI(
            api_key=resolved_key,
            timeout=timeout or settings.openai_timeout_seconds,
        )

    def transcribe(self, audio_bytes: bytes, filename: str = "recording.webm") -> str:
        validate_audio_bytes(audio_bytes, filename)
        buffer = io.BytesIO(audio_bytes)
        buffer.name = filename or "recording.webm"
        result = self.client.audio.transcriptions.create(
            model=self.stt_model,
            file=buffer,
        )
        transcript = (getattr(result, "text", "") or "").strip()
        if not transcript:
            raise InvalidAudioError("Could not transcribe any speech from the audio.")
        return transcript

    def synthesize(self, text: str) -> bytes:
        cleaned = (text or "").strip()
        if not cleaned:
            raise ValueError("Text for speech synthesis cannot be empty.")
        response = self.client.audio.speech.create(
            model=self.tts_model,
            voice=self.tts_voice,
            input=cleaned[:4000],
            response_format="mp3",
        )
        return response.content


def get_voice_service() -> VoiceService:
    """Return configured voice service (local Faster-Whisper + Piper by default)."""
    settings = get_settings()
    if settings.voice_provider.lower() == "openai":
        return OpenAIVoiceService()
    return LocalVoiceService()

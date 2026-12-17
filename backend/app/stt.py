"""Reconnaissance vocale locale et gratuite (faster-whisper, optionnelle).

- Aucun téléchargement automatique n'est déclenché à l'import : le modèle
  Whisper n'est chargé qu'à la première transcription demandée.
- L'audio reçu (WAV PCM 16 bits mono 16 kHz) est traité **en mémoire** et
  n'est jamais écrit sur disque.
- Si faster-whisper n'est pas installé, ``status()`` l'indique clairement et
  l'interface bascule sur la saisie manuelle de transcription.
"""

from __future__ import annotations

import io
import logging
import re
import threading
import wave
from dataclasses import dataclass
from typing import Protocol

from .config import settings

logger = logging.getLogger("meeting2action.stt")

MAX_AUDIO_BYTES = 4 * 1024 * 1024
MAX_AUDIO_SECONDS = 30.0
EXPECTED_RATE = 16000

# Phrases fantômes que Whisper produit sur du silence / du bruit.
_HALLUCINATIONS = (
    "sous-titrage",
    "sous-titres réalisés",
    "merci d'avoir regardé",
    "merci d’avoir regardé",
    "thanks for watching",
    "abonnez-vous",
)


class SttError(RuntimeError):
    """Erreur de transcription (audio invalide ou moteur indisponible)."""


class SttUnavailable(SttError):
    """Aucun moteur de reconnaissance vocale n'est disponible."""


@dataclass(frozen=True)
class SttResult:
    text: str
    start: float
    end: float
    confidence: float | None = None


class SttProvider(Protocol):
    name: str

    def status(self) -> tuple[bool, str]: ...

    def transcribe(self, pcm_wav: bytes, language: str, hint: str = "") -> list[SttResult]: ...


def validate_wav(data: bytes) -> float:
    """Valide un WAV PCM16 mono 16 kHz ; retourne la durée en secondes."""
    if not data:
        raise SttError("audio vide")
    if len(data) > MAX_AUDIO_BYTES:
        raise SttError("audio trop volumineux")
    try:
        with wave.open(io.BytesIO(data), "rb") as handle:
            channels, width, rate = handle.getnchannels(), handle.getsampwidth(), handle.getframerate()
            frames = handle.getnframes()
    except (wave.Error, EOFError) as exc:
        raise SttError(f"WAV invalide: {exc}") from exc
    if channels != 1 or width != 2 or rate != EXPECTED_RATE:
        raise SttError("format attendu : WAV PCM 16 bits, mono, 16000 Hz")
    duration = frames / float(rate)
    if duration > MAX_AUDIO_SECONDS:
        raise SttError(f"segment audio trop long ({duration:.1f}s > {MAX_AUDIO_SECONDS:.0f}s)")
    return duration


def wav_to_float32(data: bytes):
    """Décode un WAV PCM16 en tableau float32 [-1, 1] (évite toute dépendance à ffmpeg/PyAV)."""
    import numpy as np

    with wave.open(io.BytesIO(data), "rb") as handle:
        frames = handle.readframes(handle.getnframes())
    return np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0


def is_hallucination(text: str) -> bool:
    folded = text.strip().lower()
    if not folded:
        return True
    if re.fullmatch(r"[\W_]+", folded):
        return True
    return any(marker in folded for marker in _HALLUCINATIONS)


class FasterWhisperProvider:
    """Moteur local faster-whisper (CPU int8 par défaut)."""

    name = "faster-whisper"

    def __init__(self) -> None:
        self._model = None
        self._lock = threading.Lock()

    def status(self) -> tuple[bool, str]:
        try:
            import faster_whisper  # noqa: F401
        except ImportError:
            return False, (
                "faster-whisper n'est pas installé (pip install -r requirements-live.txt) ; "
                "utilisez la saisie manuelle."
            )
        return True, f"faster-whisper prêt (modèle {settings.stt_model}, {settings.stt_device})"

    def _load(self):
        if self._model is None:
            try:
                from faster_whisper import WhisperModel
            except ImportError as exc:
                raise SttUnavailable("faster-whisper n'est pas installé") from exc
            logger.info("loading whisper model %s", settings.stt_model)
            try:
                self._model = WhisperModel(
                    settings.stt_model,
                    device=settings.stt_device,
                    compute_type=settings.stt_compute_type,
                )
            except Exception as exc:  # noqa: BLE001 - téléchargement/GPU/etc.
                raise SttUnavailable(f"chargement du modèle Whisper impossible: {exc}") from exc
        return self._model

    def transcribe(self, pcm_wav: bytes, language: str, hint: str = "") -> list[SttResult]:
        with self._lock:
            model = self._load()
            try:
                segments, _info = model.transcribe(
                    wav_to_float32(pcm_wav),
                    language=language or None,
                    beam_size=1,
                    vad_filter=True,
                    condition_on_previous_text=False,
                    initial_prompt=hint or None,  # noms des participants : améliore les noms propres
                )
                results: list[SttResult] = []
                for seg in segments:
                    if getattr(seg, "no_speech_prob", 0.0) > 0.6:
                        continue
                    if getattr(seg, "avg_logprob", 0.0) < -1.2:
                        continue
                    text = seg.text.strip()
                    if is_hallucination(text):
                        continue
                    logprob = getattr(seg, "avg_logprob", None)
                    confidence = None
                    if logprob is not None:
                        confidence = max(0.0, min(1.0, 1.0 + logprob / 1.2))
                    results.append(SttResult(text, float(seg.start), float(seg.end), confidence))
                return results
            except SttError:
                raise
            except Exception as exc:  # noqa: BLE001
                raise SttError(f"échec de transcription: {exc}") from exc


class NullProvider:
    name = "none"

    def status(self) -> tuple[bool, str]:
        return False, "STT désactivé (STT_PROVIDER=none) ; saisie manuelle uniquement."

    def transcribe(self, pcm_wav: bytes, language: str, hint: str = "") -> list[SttResult]:
        raise SttUnavailable("STT désactivé")


_provider: SttProvider | None = None


def get_provider() -> SttProvider:
    global _provider
    if _provider is None:
        _provider = NullProvider() if settings.stt_provider == "none" else FasterWhisperProvider()
    return _provider


def set_provider(provider: SttProvider | None) -> None:
    """Remplace le moteur (tests) ; ``None`` restaure le choix par défaut."""
    global _provider
    _provider = provider

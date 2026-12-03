"""Síntesis de voz (TTS) en cascada: Piper -> eSpeak-NG.

- Piper (MIT): voces neuronales naturales. Preferente.
- eSpeak-NG (GPLv3, invocado como binario externo): respaldo universal
  para idiomas sin voz Piper. Suena robótico pero cubre 100+ idiomas.

Ambos devuelven audio WAV. Opcionalmente se reproduce en el altavoz de
la propia Raspberry con 'aplay'.
"""
from __future__ import annotations

import io
import os
import subprocess
import wave
from typing import Optional

from .languages import LanguagePack, load_settings


class TTSError(RuntimeError):
    pass


def synthesize(text: str, lang: LanguagePack) -> bytes:
    """Devuelve bytes de un WAV con la voz del idioma dado."""
    text = (text or "").strip()
    if not text:
        raise TTSError("Texto vacío")

    if lang.voice.engine == "piper":
        return _piper_wav(text, lang)
    return _espeak_wav(text, lang)


# --------------------------------------------------------------------------- #
# Piper
# --------------------------------------------------------------------------- #
def _piper_wav(text: str, lang: LanguagePack) -> bytes:
    s = load_settings()
    if not lang.voice.model:
        # Sin modelo configurado -> respaldo a eSpeak.
        return _espeak_wav(text, lang)

    model_path = lang.voice.model
    if not os.path.isabs(model_path):
        model_path = os.path.join(s.voices_dir, model_path)

    if not os.path.exists(model_path):
        raise TTSError(
            f"Falta la voz Piper '{os.path.basename(model_path)}'. "
            f"Descárgala con scripts/download_models.sh"
        )

    try:
        proc = subprocess.run(
            [s.piper_bin, "--model", model_path, "--output_file", "-"],
            input=text.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
        )
    except FileNotFoundError as exc:
        raise TTSError(
            f"No se encontró el binario de Piper ('{s.piper_bin}')."
        ) from exc
    except subprocess.CalledProcessError as exc:
        raise TTSError(f"Piper falló: {exc.stderr.decode(errors='ignore')}") from exc

    return proc.stdout


# --------------------------------------------------------------------------- #
# eSpeak-NG
# --------------------------------------------------------------------------- #
def _espeak_wav(text: str, lang: LanguagePack) -> bytes:
    voice = lang.voice.espeak_voice or lang.code
    try:
        proc = subprocess.run(
            ["espeak-ng", "-v", voice, "--stdout", text],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
        )
    except FileNotFoundError as exc:
        raise TTSError("No se encontró 'espeak-ng'. Instálalo (apt install espeak-ng).") from exc
    except subprocess.CalledProcessError as exc:
        raise TTSError(f"eSpeak-NG falló: {exc.stderr.decode(errors='ignore')}") from exc
    return proc.stdout


# --------------------------------------------------------------------------- #
# Reproducción local (altavoz de la Raspberry)
# --------------------------------------------------------------------------- #
def play_wav(wav_bytes: bytes, device: Optional[str] = None) -> None:
    s = load_settings()
    dev = device or s.aplay_device
    try:
        subprocess.run(
            ["aplay", "-q", "-D", dev, "-"],
            input=wav_bytes,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
    except FileNotFoundError as exc:
        raise TTSError("No se encontró 'aplay' (apt install alsa-utils).") from exc


def wav_duration_seconds(wav_bytes: bytes) -> float:
    try:
        with wave.open(io.BytesIO(wav_bytes), "rb") as w:
            frames = w.getnframes()
            rate = w.getframerate() or 1
            return frames / float(rate)
    except Exception:
        return 0.0

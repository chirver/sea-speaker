"""API FastAPI de SeaSpeaker.

Rutas principales:
  GET  /                 -> interfaz web (responsive + táctil)
  GET  /api/config       -> capacidades del servidor (streaming, licencias…)
  GET  /api/languages    -> idiomas disponibles (activados y con licencia)
  POST /api/translate    -> traduce texto (texto completo)
  POST /api/prepare      -> traduce y trocea en frases (para streaming)
  POST /api/tts          -> sintetiza UNA frase ya traducida -> WAV (streaming)
  POST /api/speak        -> traduce + sintetiza todo -> WAV (uso headless/API)
  GET  /api/license      -> estado de la licencia
  POST /api/license      -> activa una licencia
"""
from __future__ import annotations

import io
import os

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import __version__
from .languages import available_languages, language_catalog, load_settings
from .licensing import activate, load_active
from .text_split import split_sentences
from .translate import translate as do_translate
from .tts import TTSError, play_wav, synthesize

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")

app = FastAPI(title="SeaSpeaker", version=__version__)


# --------------------------------------------------------------------------- #
# Modelos de petición
# --------------------------------------------------------------------------- #
class TranslateReq(BaseModel):
    text: str
    source: str
    target: str


class PrepareReq(BaseModel):
    text: str
    source: str | None = None
    target: str


class TTSReq(BaseModel):
    text: str            # frase YA traducida
    target: str          # idioma de la voz
    play: bool = False   # reproducir en el altavoz de la Pi


class SpeakReq(BaseModel):
    text: str
    source: str | None = None
    target: str
    play: bool = True


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _require(code: str):
    for l in available_languages():
        if l.code == code:
            return l
    raise HTTPException(400, f"Idioma '{code}' no disponible (desactivado o sin licencia)")


# --------------------------------------------------------------------------- #
# Info / config
# --------------------------------------------------------------------------- #
@app.get("/api/health")
def health():
    return {"ok": True, "version": __version__}


@app.get("/api/config")
def config():
    s = load_settings()
    info = load_active(s)
    return {
        "version": __version__,
        "stream_by_sentence": s.stream_by_sentence,
        "play_on_device": s.play_on_device,
        "licensing_enabled": s.licensing_enabled,
        "license": {
            "valid": info.valid,
            "customer": info.customer,
            "expires": info.expires,
            "reason": info.reason,
        },
    }


@app.get("/api/languages")
def languages():
    return {"languages": language_catalog()}


# --------------------------------------------------------------------------- #
# Traducción
# --------------------------------------------------------------------------- #
@app.post("/api/translate")
def translate(req: TranslateReq):
    src = _require(req.source)
    tgt = _require(req.target)
    try:
        out = do_translate(req.text, src.argos, tgt.argos)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(500, f"Error de traducción: {exc}")
    return {"text": out}


@app.post("/api/prepare")
def prepare(req: PrepareReq):
    """Traduce (si source != target) y devuelve las frases listas para TTS."""
    s = load_settings()
    tgt = _require(req.target)
    text = req.text
    if req.source and req.source != req.target:
        src = _require(req.source)
        try:
            text = do_translate(req.text, src.argos, tgt.argos)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(500, f"Error de traducción: {exc}")
    sentences = split_sentences(text, s.max_sentence_chars)
    return {"text": text, "sentences": sentences}


# --------------------------------------------------------------------------- #
# Síntesis
# --------------------------------------------------------------------------- #
@app.post("/api/tts")
def tts(req: TTSReq):
    """Sintetiza UNA frase ya traducida. Pensado para streaming desde el cliente."""
    s = load_settings()
    tgt = _require(req.target)
    try:
        wav = synthesize(req.text, tgt)
    except TTSError as exc:
        raise HTTPException(500, str(exc))
    if req.play and s.play_on_device:
        try:
            play_wav(wav)
        except TTSError:
            pass
    return StreamingResponse(io.BytesIO(wav), media_type="audio/wav")


@app.post("/api/speak")
def speak(req: SpeakReq):
    """Traduce + sintetiza TODO el texto y devuelve un único WAV (uso headless/API)."""
    s = load_settings()
    tgt = _require(req.target)
    text = req.text
    if req.source and req.source != req.target:
        src = _require(req.source)
        try:
            text = do_translate(req.text, src.argos, tgt.argos)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(500, f"Error de traducción: {exc}")
    try:
        wav = synthesize(text, tgt)
    except TTSError as exc:
        raise HTTPException(500, str(exc))
    if req.play and s.play_on_device:
        try:
            play_wav(wav)
        except TTSError:
            pass
    return StreamingResponse(
        io.BytesIO(wav),
        media_type="audio/wav",
        headers={"Content-Disposition": 'inline; filename="sea-speaker.wav"'},
    )


# --------------------------------------------------------------------------- #
# Licencias
# --------------------------------------------------------------------------- #
class LicenseReq(BaseModel):
    key: str


@app.get("/api/license")
def license_status():
    s = load_settings()
    info = load_active(s)
    return {
        "licensing_enabled": s.licensing_enabled,
        "valid": info.valid,
        "customer": info.customer,
        "languages": info.languages,
        "expires": info.expires,
        "reason": info.reason,
    }


@app.post("/api/license")
def license_activate(req: LicenseReq):
    s = load_settings()
    if not s.licensing_enabled:
        raise HTTPException(400, "El sistema de licencias está desactivado en config.yaml")
    info = activate(s, req.key)
    if not info.valid:
        raise HTTPException(400, f"Licencia no válida: {info.reason}")
    # Refresca la caché de idiomas disponibles.
    return {
        "valid": True,
        "customer": info.customer,
        "languages": info.languages,
        "expires": info.expires,
    }


# --------------------------------------------------------------------------- #
# Interfaz web
# --------------------------------------------------------------------------- #
@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

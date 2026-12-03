"""API FastAPI de SeaSpeaker.

Rutas:
  GET  /                -> interfaz web (responsive + táctil)
  GET  /api/languages   -> idiomas activados (packs)
  POST /api/translate   -> traduce texto
  POST /api/speak       -> traduce (opcional) + sintetiza voz -> WAV
"""
from __future__ import annotations

import io
import os

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import __version__
from .languages import language_catalog, load_settings
from .tts import TTSError, play_wav, synthesize
from .translate import translate as do_translate

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")

app = FastAPI(title="SeaSpeaker", version=__version__)


class TranslateReq(BaseModel):
    text: str
    source: str
    target: str


class SpeakReq(BaseModel):
    text: str
    source: str | None = None   # si se indica, traduce antes de hablar
    target: str                 # idioma de la voz (y destino de traducción)
    play: bool = True           # reproducir en el altavoz de la Pi


@app.get("/api/health")
def health():
    return {"ok": True, "version": __version__}


@app.get("/api/languages")
def languages():
    return {"languages": language_catalog()}


@app.post("/api/translate")
def translate(req: TranslateReq):
    s = load_settings()
    src = s.by_code(req.source)
    tgt = s.by_code(req.target)
    if src is None or tgt is None:
        raise HTTPException(400, "Idioma no disponible en los packs activados")
    try:
        out = do_translate(req.text, src.argos, tgt.argos)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(500, f"Error de traducción: {exc}")
    return {"text": out}


@app.post("/api/speak")
def speak(req: SpeakReq):
    s = load_settings()
    tgt = s.by_code(req.target)
    if tgt is None or not tgt.enabled:
        raise HTTPException(400, "Idioma destino no disponible")

    text = req.text
    translated = None
    if req.source and req.source != req.target:
        src = s.by_code(req.source)
        if src is None:
            raise HTTPException(400, "Idioma origen no disponible")
        try:
            text = do_translate(req.text, src.argos, tgt.argos)
            translated = text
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
            pass  # si no hay altavoz, seguimos devolviendo el WAV al navegador

    headers = {"Content-Disposition": 'inline; filename="sea-speaker.wav"'}
    if translated is not None:
        # Texto traducido disponible para la UI (cabecera segura ascii-safe).
        headers["X-Translated-Len"] = str(len(translated))
    return StreamingResponse(io.BytesIO(wav), media_type="audio/wav", headers=headers)


# Interfaz web (se monta al final para no tapar las rutas /api).
@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

"""Carga y validación del catálogo de packs de idioma (config.yaml)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Dict, List, Optional

import yaml

CONFIG_PATH = os.environ.get(
    "SEASPEAKER_CONFIG",
    os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.yaml"),
)


@dataclass
class Voice:
    engine: str                      # "piper" | "espeak"
    model: Optional[str] = None      # piper .onnx (nombre de fichero)
    espeak_voice: Optional[str] = None


@dataclass
class LanguagePack:
    code: str
    name: str
    argos: str
    enabled: bool
    voice: Voice
    flag: str = ""


@dataclass
class Settings:
    host: str
    port: int
    play_on_device: bool
    aplay_device: str
    piper_bin: str
    voices_dir: str
    stream_by_sentence: bool
    max_sentence_chars: int
    licensing_enabled: bool
    public_key: str
    license_file: str
    languages: List[LanguagePack] = field(default_factory=list)

    @property
    def enabled_languages(self) -> List[LanguagePack]:
        return [l for l in self.languages if l.enabled]

    def by_code(self, code: str) -> Optional[LanguagePack]:
        for l in self.languages:
            if l.code == code:
                return l
        return None


@lru_cache(maxsize=1)
def load_settings() -> Settings:
    with open(CONFIG_PATH, "r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)

    server = raw.get("server", {})
    paths = raw.get("paths", {})
    tts = raw.get("tts", {})
    lic = raw.get("licensing", {})

    langs: List[LanguagePack] = []
    for item in raw.get("languages", []):
        v = item.get("voice", {})
        langs.append(
            LanguagePack(
                code=item["code"],
                name=item["name"],
                argos=item["argos"],
                enabled=bool(item.get("enabled", False)),
                flag=item.get("flag", ""),
                voice=Voice(
                    engine=v.get("engine", "espeak"),
                    model=v.get("model"),
                    espeak_voice=v.get("espeak_voice"),
                ),
            )
        )

    base = os.path.dirname(os.path.dirname(__file__))
    voices_dir = paths.get("voices_dir", "voices")
    if not os.path.isabs(voices_dir):
        voices_dir = os.path.join(base, voices_dir)

    return Settings(
        host=server.get("host", "0.0.0.0"),
        port=int(server.get("port", 8000)),
        play_on_device=bool(server.get("play_on_device", False)),
        aplay_device=server.get("aplay_device", "default"),
        piper_bin=paths.get("piper_bin", "piper"),
        voices_dir=voices_dir,
        stream_by_sentence=bool(tts.get("stream_by_sentence", True)),
        max_sentence_chars=int(tts.get("max_sentence_chars", 400)),
        licensing_enabled=bool(lic.get("enabled", False)),
        public_key=lic.get("public_key", ""),
        license_file=lic.get("license_file", "license.key"),
        languages=langs,
    )


def available_languages(settings: Optional[Settings] = None) -> List[LanguagePack]:
    """Packs activados Y permitidos por la licencia activa."""
    from .licensing import load_active

    s = settings or load_settings()
    info = load_active(s)
    return [l for l in s.enabled_languages if info.allows(l.code)]


def language_catalog() -> List[Dict]:
    """Lista de idiomas disponibles para exponer en la API/web."""
    return [
        {"code": l.code, "name": l.name, "flag": l.flag, "engine": l.voice.engine}
        for l in available_languages()
    ]

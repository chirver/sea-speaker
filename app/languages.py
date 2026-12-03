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


@dataclass
class Settings:
    host: str
    port: int
    play_on_device: bool
    aplay_device: str
    piper_bin: str
    voices_dir: str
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

    langs: List[LanguagePack] = []
    for item in raw.get("languages", []):
        v = item.get("voice", {})
        langs.append(
            LanguagePack(
                code=item["code"],
                name=item["name"],
                argos=item["argos"],
                enabled=bool(item.get("enabled", False)),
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
        play_on_device=bool(server.get("play_on_device", True)),
        aplay_device=server.get("aplay_device", "default"),
        piper_bin=paths.get("piper_bin", "piper"),
        voices_dir=voices_dir,
        languages=langs,
    )


def language_catalog() -> List[Dict]:
    """Lista de idiomas activados para exponer en la API/web."""
    s = load_settings()
    return [
        {"code": l.code, "name": l.name, "engine": l.voice.engine}
        for l in s.enabled_languages
    ]

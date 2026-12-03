"""Motor de traducción offline basado en Argos Translate (licencia MIT).

Argos permite uso comercial.  Para ampliar idiomas se pueden instalar más
paquetes .argosmodel (datos derivados de OPUS-MT, CC-BY 4.0 -> requiere
atribución en producción comercial).
"""
from __future__ import annotations

import threading
from typing import List, Tuple

_lock = threading.Lock()
_ready = False


def _ensure_loaded() -> None:
    global _ready
    if _ready:
        return
    with _lock:
        if _ready:
            return
        # Importa de forma perezosa para no penalizar el arranque.
        import argostranslate.translate  # noqa: F401
        _ready = True


def installed_pairs() -> List[Tuple[str, str]]:
    """Pares (origen, destino) que Argos tiene instalados."""
    import argostranslate.translate as t

    langs = t.get_installed_languages()
    pairs = []
    for a in langs:
        for b in langs:
            if a.code == b.code:
                continue
            if a.get_translation(b) is not None:
                pairs.append((a.code, b.code))
    return pairs


def translate(text: str, source: str, target: str) -> str:
    """Traduce 'text' de 'source' a 'target' (códigos Argos, p. ej. es/en).

    Si no existe par directo, Argos encadena por inglés automáticamente.
    """
    text = (text or "").strip()
    if not text:
        return ""
    if source == target:
        return text

    _ensure_loaded()
    import argostranslate.translate as t

    return t.translate(text, source, target)

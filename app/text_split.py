"""Troceo de texto en frases para streaming de audio."""
from __future__ import annotations

import re
from typing import List

# Divide tras . ! ? … 。！？ manteniendo el signo, y también por saltos de línea.
_SPLIT_RE = re.compile(r"(?<=[\.\!\?…。！？])\s+|\n+")


def split_sentences(text: str, max_chars: int = 400) -> List[str]:
    text = (text or "").strip()
    if not text:
        return []

    rough = [p.strip() for p in _SPLIT_RE.split(text) if p and p.strip()]

    out: List[str] = []
    for part in rough:
        if len(part) <= max_chars:
            out.append(part)
            continue
        # Frase muy larga: partir por comas o por longitud.
        buf = ""
        for chunk in re.split(r"(?<=[,;:])\s+", part):
            if len(buf) + len(chunk) + 1 <= max_chars:
                buf = f"{buf} {chunk}".strip()
            else:
                if buf:
                    out.append(buf)
                buf = chunk
                while len(buf) > max_chars:
                    out.append(buf[:max_chars])
                    buf = buf[max_chars:]
        if buf:
            out.append(buf)
    return out

#!/usr/bin/env bash
# Descarga los modelos de los packs ACTIVADOS:
#   - voces Piper (.onnx + .onnx.json) desde Hugging Face (rhasspy/piper-voices)
#   - paquetes de traducción Argos para cada par entre idiomas activados
#
# Edita la lista VOICES de abajo para que coincida con tu config.yaml.
set -euo pipefail

HERE="$(cd "$(dirname "$0")/.." && pwd)"
cd "$HERE"
VOICES_DIR="$HERE/voices"
mkdir -p "$VOICES_DIR"

HF="https://huggingface.co/rhasspy/piper-voices/resolve/main"

# ---- Voces Piper: ruta_en_HF  nombre_de_fichero_local ------------------------
# Formato de ruta HF: <lang>/<locale>/<voz>/<calidad>/<fichero>.onnx
download_voice () {
  local path="$1"      # p.ej. es/es_ES/sharvard/medium/es_ES-sharvard-medium.onnx
  local fname; fname="$(basename "$path")"
  if [ ! -f "$VOICES_DIR/$fname" ]; then
    echo "==> Voz Piper: $fname"
    curl -L "$HF/$path"       -o "$VOICES_DIR/$fname"
    curl -L "$HF/$path.json"  -o "$VOICES_DIR/$fname.json"
  fi
}

# Coinciden con los packs enabled:true del config.yaml de ejemplo.
download_voice "es/es_ES/sharvard/medium/es_ES-sharvard-medium.onnx"
download_voice "en/en_US/amy/medium/en_US-amy-medium.onnx"
download_voice "fr/fr_FR/siwis/medium/fr_FR-siwis-medium.onnx"
download_voice "de/de_DE/thorsten/medium/de_DE-thorsten-medium.onnx"
download_voice "it/it_IT/riccardo/x_low/it_IT-riccardo-x_low.onnx"
download_voice "pt/pt_BR/faber/medium/pt_BR-faber-medium.onnx"

# ---- Paquetes de traducción Argos ------------------------------------------
# Instala TODOS los pares entre los idiomas que uses.  Argos puede pivotar por
# inglés, así que como mínimo instala X<->en para cada idioma.
echo "==> Paquetes de traducción Argos…"
# shellcheck disable=SC1091
[ -f "$HERE/.venv/bin/activate" ] && source "$HERE/.venv/bin/activate"

python3 - <<'PY'
import itertools
import argostranslate.package as pkg

# Códigos Argos de los idiomas activados (deben coincidir con config.yaml).
CODES = ["es", "en", "fr", "de", "it", "pt"]

pkg.update_package_index()
available = pkg.get_available_packages()

def find(frm, to):
    for p in available:
        if p.from_code == frm and p.to_code == to:
            return p
    return None

wanted = set()
for a, b in itertools.permutations(CODES, 2):
    wanted.add((a, b))

installed = 0
for frm, to in sorted(wanted):
    p = find(frm, to)
    if p is None:
        # No hay par directo; se resolverá por pivote vía inglés en tiempo real.
        continue
    print(f"    instalando {frm}->{to}")
    p.install()
    installed += 1

# Garantiza X<->en (hub de pivote) para todos.
for c in CODES:
    for frm, to in [(c, "en"), ("en", c)]:
        p = find(frm, to)
        if p:
            p.install()

print(f"==> Argos: {installed} pares directos instalados (+ hubs en inglés).")
PY

echo ""
echo "==> Modelos listos en: $VOICES_DIR"

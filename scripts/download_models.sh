#!/usr/bin/env bash
# Descarga los modelos de los packs ACTIVADOS leyendo config.yaml:
#   - voces Piper (.onnx + .onnx.json) desde Hugging Face (rhasspy/piper-voices)
#   - paquetes de traducción Argos para los idiomas activados (+ hub inglés)
#
# Las rutas de las voces Piper se DERIVAN del nombre del modelo, así que para
# añadir un idioma basta con ponerlo en config.yaml.  Si una voz no existe en
# el repositorio, se avisa y se continúa (no aborta).
set -uo pipefail

HERE="$(cd "$(dirname "$0")/.." && pwd)"
cd "$HERE"
VOICES_DIR="$HERE/voices"
mkdir -p "$VOICES_DIR"

# shellcheck disable=SC1091
[ -f "$HERE/.venv/bin/activate" ] && source "$HERE/.venv/bin/activate"

HF="https://huggingface.co/rhasspy/piper-voices/resolve/main"

echo "==> Leyendo packs activados de config.yaml…"

# Extrae: lista de modelos Piper y lista de códigos Argos de packs enabled.
mapfile -t PIPER_MODELS < <(python3 - <<'PY'
import yaml
cfg = yaml.safe_load(open("config.yaml"))
for l in cfg.get("languages", []):
    if not l.get("enabled"): continue
    v = l.get("voice", {})
    if v.get("engine") == "piper" and v.get("model"):
        print(v["model"])
PY
)

mapfile -t ARGOS_CODES < <(python3 - <<'PY'
import yaml
cfg = yaml.safe_load(open("config.yaml"))
codes = [l["argos"] for l in cfg.get("languages", []) if l.get("enabled")]
print("\n".join(dict.fromkeys(codes)))
PY
)

# ---- Voces Piper -----------------------------------------------------------
# Deriva la ruta HF del nombre:  xx_YY-voz-calidad.onnx -> xx/xx_YY/voz/calidad/<fichero>
derive_path () {
  local f="$1"                      # p.ej. ru_RU-dmitri-medium.onnx
  local base="${f%.onnx}"           # ru_RU-dmitri-medium
  local locale="${base%%-*}"        # ru_RU
  local rest="${base#*-}"           # dmitri-medium
  local voice="${rest%%-*}"         # dmitri
  local quality="${rest##*-}"       # medium
  local lang="${locale%%_*}"        # ru
  echo "$lang/$locale/$voice/$quality/$f"
}

echo "==> Descargando ${#PIPER_MODELS[@]} voces Piper…"
for model in "${PIPER_MODELS[@]}"; do
  [ -f "$VOICES_DIR/$model" ] && { echo "    ya existe: $model"; continue; }
  path="$(derive_path "$model")"
  echo "    $model"
  if ! curl -fSL "$HF/$path"      -o "$VOICES_DIR/$model" 2>/dev/null; then
    echo "    ⚠️  no se pudo descargar $model ($path). Revisa el nombre en config.yaml."
    rm -f "$VOICES_DIR/$model"
    continue
  fi
  curl -fSL "$HF/$path.json" -o "$VOICES_DIR/$model.json" 2>/dev/null \
    || echo "    ⚠️  falta el .json de $model"
done

# ---- Paquetes de traducción Argos -----------------------------------------
echo "==> Instalando paquetes de traducción Argos…"
python3 - "${ARGOS_CODES[@]}" <<'PY'
import sys, itertools
import argostranslate.package as pkg

codes = sys.argv[1:]
pkg.update_package_index()
available = pkg.get_available_packages()

def find(frm, to):
    for p in available:
        if p.from_code == frm and p.to_code == to:
            return p
    return None

installed = 0
# Pares directos entre idiomas activados (los que existan).
for frm, to in itertools.permutations(codes, 2):
    p = find(frm, to)
    if p:
        print(f"    {frm}->{to}")
        p.install(); installed += 1

# Garantiza X<->en (hub de pivote) para todos.
for c in codes:
    for frm, to in [(c, "en"), ("en", c)]:
        if frm == to: continue
        p = find(frm, to)
        if p:
            p.install()

print(f"==> Argos: {installed} pares directos instalados (+ hubs en inglés).")
print("    (Los pares sin modelo directo se resuelven por pivote vía inglés.)")
PY

echo ""
echo "==> Modelos listos en: $VOICES_DIR"
echo "    Voces descargadas:"
ls -1 "$VOICES_DIR"/*.onnx 2>/dev/null | sed 's#.*/#      #' || echo "      (ninguna)"

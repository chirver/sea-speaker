#!/usr/bin/env bash
# Instala dependencias del sistema y de Python para SeaSpeaker en Raspberry Pi.
set -euo pipefail

HERE="$(cd "$(dirname "$0")/.." && pwd)"
cd "$HERE"

echo "==> Paquetes del sistema (apt)…"
sudo apt-get update
sudo apt-get install -y \
  python3 python3-venv python3-pip \
  espeak-ng \
  alsa-utils \
  chromium-browser || sudo apt-get install -y chromium || true

echo "==> Entorno virtual de Python…"
python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo "==> Piper (binario neuronal TTS)…"
# Descarga el binario de Piper para ARM64 (Raspberry Pi 64-bit).
# Ajusta la arquitectura si usas Raspberry Pi OS de 32-bit (armv7 -> armhf).
PIPER_DIR="$HERE/piper"
if [ ! -x "$PIPER_DIR/piper" ]; then
  mkdir -p "$PIPER_DIR"
  ARCH="$(uname -m)"
  case "$ARCH" in
    aarch64|arm64) PKG="piper_linux_aarch64.tar.gz" ;;
    armv7l|armhf)  PKG="piper_linux_armv7l.tar.gz" ;;
    x86_64)        PKG="piper_linux_x86_64.tar.gz" ;;
    *) echo "Arquitectura no reconocida: $ARCH"; PKG="piper_linux_aarch64.tar.gz" ;;
  esac
  echo "    Descargando $PKG …"
  curl -L "https://github.com/rhasspy/piper/releases/latest/download/$PKG" \
    -o "$PIPER_DIR/piper.tar.gz"
  tar -xzf "$PIPER_DIR/piper.tar.gz" -C "$PIPER_DIR" --strip-components=1
  rm -f "$PIPER_DIR/piper.tar.gz"
fi

echo ""
echo "==> Hecho. Ahora descarga los modelos:"
echo "    scripts/download_models.sh"
echo ""
echo "    Y añade el binario de Piper al config.yaml si no está en el PATH:"
echo "      paths.piper_bin: \"$PIPER_DIR/piper\""

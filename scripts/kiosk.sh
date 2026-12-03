#!/usr/bin/env bash
# Lanza Chromium a pantalla completa apuntando al servidor local.
# Pensado para la pantalla táctil de la Raspberry.
set -euo pipefail

URL="${1:-http://localhost:8000}"

# Espera a que el backend responda antes de abrir el navegador.
for i in $(seq 1 30); do
  if curl -fsS "$URL/api/health" >/dev/null 2>&1; then break; fi
  sleep 1
done

BIN="chromium-browser"
command -v "$BIN" >/dev/null 2>&1 || BIN="chromium"

exec "$BIN" \
  --kiosk \
  --noerrdialogs \
  --disable-infobars \
  --disable-translate \
  --no-first-run \
  --incognito \
  --touch-events=enabled \
  --overscroll-history-navigation=0 \
  "$URL"

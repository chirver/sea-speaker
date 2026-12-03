# 🌊 SeaSpeaker

Traductor de voz **offline** para Raspberry Pi. Escribes un texto, se traduce a
otro idioma y se **reproduce con una voz neuronal natural** — sin internet y
**sin clonar voces**. Acceso por **web** (móvil/PC) y por **pantalla táctil**
(modo kiosko).

> Alternativa a herramientas tipo "voice cloner" pero usando voces ya
> entrenadas: nada de grabar ni clonar. Todo corre en la propia Pi.

## Arquitectura

```
TEXTO ─▶ Argos Translate ─▶ TTS en cascada ─▶ altavoz / navegador
            (traducción)     Piper → eSpeak-NG
```

- **Traducción:** [Argos Translate](https://github.com/argosopentech/argos-translate) (MIT, offline).
- **Voz:** [Piper](https://github.com/rhasspy/piper) (voces neuronales naturales) con respaldo a
  **eSpeak-NG** para idiomas sin voz Piper.
- **Backend:** FastAPI + Uvicorn. **Frontend:** una sola página responsive que
  sirve tanto en navegador como en la táctil (Chromium kiosko).

## Packs de idioma (modelo "cobrar por idioma")

Cada idioma es un **pack** en [`config.yaml`](config.yaml): traducción + voz,
activable con `enabled: true/false`. Solo los packs activados aparecen en la
interfaz. Esto mapea 1:1 con un modelo de negocio de cobro por idioma.

```yaml
- code: fr
  name: "Français"
  argos: fr
  enabled: true
  voice:
    engine: piper
    model: fr_FR-siwis-medium.onnx
```

## Instalación en la Raspberry Pi

Recomendado: **Raspberry Pi 5 (4/8 GB)** o **Pi 4 (4 GB)**, Raspberry Pi OS 64-bit.

```bash
git clone https://github.com/chirver/sea-speaker.git
cd sea-speaker
bash scripts/install.sh          # deps del sistema + Python + binario Piper
bash scripts/download_models.sh  # voces Piper + paquetes de traducción Argos
```

Arranca el servidor:

```bash
source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Abre **http://IP_DE_LA_PI:8000** en el móvil/PC, o usa la pantalla táctil.

## Arranque automático (servicio)

```bash
sudo cp systemd/sea-speaker.service /etc/systemd/system/
sudo cp systemd/sea-speaker-kiosk.service /etc/systemd/system/   # solo si hay pantalla
sudo systemctl daemon-reload
sudo systemctl enable --now sea-speaker.service
sudo systemctl enable --now sea-speaker-kiosk.service            # kiosko táctil
```

> Ajusta `User=` y las rutas de los `.service` a tu usuario/instalación
> (vienen con `pi` y `/home/pi/sea-speaker`).

## API

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/` | Interfaz web. |
| GET | `/api/languages` | Idiomas (packs) activados. |
| POST | `/api/translate` | `{text, source, target}` → `{text}`. |
| POST | `/api/speak` | `{text, source?, target, play}` → audio WAV (y lo reproduce en la Pi si `play_on_device`). |

```bash
curl -X POST http://localhost:8000/api/speak \
  -H 'Content-Type: application/json' \
  -d '{"text":"Hola, bienvenido","source":"es","target":"en","play":true}' \
  --output salida.wav
```

## Añadir un idioma

1. Mira si hay voz en [piper-voices](https://huggingface.co/rhasspy/piper-voices).
   - Si la hay → `engine: piper` con el nombre del `.onnx`.
   - Si no → `engine: espeak` con `espeak_voice: <código>`.
2. Añade el bloque al `config.yaml` con `enabled: true`.
3. Añade su descarga en `scripts/download_models.sh` (voz Piper + pares Argos).
4. Reinicia el servicio.

## Licencias

Pila **100% apta para uso comercial**. Detalle y obligaciones (atribución
OPUS-MT, licencia por voz Piper, uso de eSpeak-NG como binario) en
[`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md).

## Rendimiento orientativo

- **Pi 5:** traducción + voz casi instantáneo.
- **Pi 4:** ~1–3 s por frase. Para textos largos conviene trocear por frases.

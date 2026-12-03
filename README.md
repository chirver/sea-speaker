# 🌊 SeaSpeaker

Traductor de voz **offline** para Raspberry Pi. Escribes un texto, se traduce a
otro idioma y se **reproduce con una voz neuronal natural** — sin internet y
**sin clonar voces**. Acceso por **web** (móvil/PC) y por **pantalla táctil**
(modo kiosko), con **streaming** de audio frase a frase y un **sistema de
licencias por idioma** para comercializarlo.

## Arquitectura

```
TEXTO ─▶ Argos Translate ─▶ TTS en cascada ─▶ streaming de audio
            (traducción)     Piper → eSpeak-NG    (frase a frase)
```

- **Traducción:** [Argos Translate](https://github.com/argosopentech/argos-translate) (MIT, offline).
- **Voz:** [Piper](https://github.com/rhasspy/piper) (voces neuronales naturales) con respaldo a
  **eSpeak-NG** para idiomas sin voz Piper.
- **Backend:** FastAPI + Uvicorn. **Frontend:** web responsive (HTML/CSS/JS, sin
  dependencias externas) que sirve en navegador y en la táctil (Chromium kiosko).

## Funcionalidades

- 🌍 **20 idiomas** preconfigurados (15 con voz Piper natural, 4 con eSpeak-NG).
- ⚡ **Streaming**: el audio empieza a sonar en cuanto está la primera frase; la
  siguiente se genera mientras suena la actual (menor latencia en textos largos).
- 🎨 **Interfaz profesional**: tema claro/oscuro, resaltado de la frase que suena,
  diseño táctil (botones grandes), copiar traducción, descargar WAV.
- 🔐 **Licencias por idioma**: cada pack se activa con una licencia firmada
  (verificación **offline** con Ed25519). Base del modelo "cobrar por idioma".

## Packs de idioma (modelo "cobrar por idioma")

Cada idioma es un **pack** en [`config.yaml`](config.yaml): traducción + voz.
Un pack aparece en la interfaz si:

```
enabled: true   Y   (licensing.enabled == false   O   el idioma está en la licencia)
```

```yaml
- { code: ru, name: "Русский", flag: "🇷🇺", argos: ru, enabled: true,
    voice: { engine: piper, model: ru_RU-dmitri-medium.onnx } }
```

## Instalación en la Raspberry Pi

Recomendado: **Raspberry Pi 5 (4/8 GB)** o **Pi 4 (4 GB)**, Raspberry Pi OS 64-bit.

```bash
git clone https://github.com/chirver/sea-speaker.git
cd sea-speaker
bash scripts/install.sh          # deps del sistema + Python + binario Piper
bash scripts/download_models.sh  # voces Piper + paquetes Argos (lee config.yaml)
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
| GET | `/api/config` | Capacidades (streaming, licencias, versión). |
| GET | `/api/languages` | Idiomas disponibles (activados y con licencia). |
| POST | `/api/translate` | `{text, source, target}` → `{text}`. |
| POST | `/api/prepare` | `{text, source?, target}` → `{text, sentences[]}` (traduce y trocea). |
| POST | `/api/tts` | `{text, target}` → WAV de **una frase** (usado por el streaming). |
| POST | `/api/speak` | `{text, source?, target, play}` → WAV completo (uso headless/API). |
| GET/POST | `/api/license` | Estado / activación de licencia. |

## Sistema de licencias (comercialización por idioma)

Verificación **100% offline** con firma Ed25519. El vendedor firma; el
dispositivo verifica con la clave pública. No se puede falsificar sin la privada.

**1. Generar tu par de claves (una vez):**

```bash
python3 scripts/gen_keypair.py
# Pega la CLAVE PÚBLICA en config.yaml -> licensing.public_key
# Guarda en secreto vendor_private_key.txt (NO la subas a git)
```

**2. Activar el sistema** en `config.yaml`:

```yaml
licensing:
  enabled: true
```

**3. Emitir una licencia para un cliente:**

```bash
python3 scripts/make_license.py \
  --customer "Hotel Mar S.L." \
  --languages es,en,ru \
  --days 365 \
  --private-key-file vendor_private_key.txt
# -> imprime una clave SEASPK1.… que das al cliente
```

**4. El cliente la activa** en la web (⚙️ Ajustes → "Activar licencia") o por API:

```bash
curl -X POST http://localhost:8000/api/license \
  -H 'Content-Type: application/json' -d '{"key":"SEASPK1.…"}'
```

Solo los idiomas incluidos en la licencia (y con `enabled: true`) quedan
disponibles. Usa `--languages "*"` para todos y `--days 0` para sin caducidad.

> En la **demo** `licensing.enabled` viene en `false`, así que se ven todos los
> packs activados sin necesidad de licencia.

## Añadir un idioma

1. Mira si hay voz en [piper-voices](https://huggingface.co/rhasspy/piper-voices).
   - Si la hay → `engine: piper` con el nombre exacto del `.onnx`.
   - Si no → `engine: espeak` con `espeak_voice: <código>`.
2. Añade el bloque al `config.yaml` con `enabled: true`.
3. `bash scripts/download_models.sh` (deriva la ruta de la voz del nombre).
4. Reinicia el servicio.

## Licencias de terceros (uso comercial)

Pila **100% apta para uso comercial**. Obligaciones (atribución OPUS-MT,
licencia por voz Piper, eSpeak-NG como binario) en
[`THIRD_PARTY_LICENSES.md`](THIRD_PARTY_LICENSES.md).

## Rendimiento orientativo

- **Pi 5:** traducción + voz casi instantáneo.
- **Pi 4:** ~1–3 s por frase; el streaming oculta gran parte de la latencia.

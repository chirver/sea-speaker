# Licencias de terceros (uso COMERCIAL)

SeaSpeaker usa únicamente componentes compatibles con uso comercial.
Revisa estas condiciones antes de vender el producto.

| Componente | Función | Licencia | Comercial | Notas |
|-----------|---------|----------|-----------|-------|
| **Argos Translate** | Traducción | MIT | ✅ Sí | Libre, sin condiciones especiales. |
| **Paquetes de idioma Argos / OPUS-MT** | Modelos de traducción | CC-BY 4.0 (la mayoría) | ✅ Sí | **Requiere atribución**: cita "Helsinki-NLP / OPUS-MT" en los créditos del producto. |
| **Piper** (código) | Motor TTS | MIT | ✅ Sí | Libre. |
| **Voces Piper (.onnx)** | Voces | Varía por voz | ⚠️ Revisar | Cada voz tiene su licencia (según el dataset de origen). **Verifica la licencia de CADA voz** que incluyas en un pack comercial antes de venderla. |
| **eSpeak-NG** | TTS respaldo | GPLv3 | ✅ Sí (con cuidado) | Se invoca como **binario externo** (subprocess), no se enlaza al código -> no "contamina" tu software propietario. Si lo rediseñas/modificas y lo distribuyes, aplican las obligaciones GPL sobre eSpeak-NG. |
| **FastAPI / Uvicorn / Pydantic / PyYAML** | Backend web | MIT / BSD / Apache | ✅ Sí | Libres. |

## Recomendaciones para la versión comercial

1. **Atribución OPUS-MT/Argos**: añade una pantalla de "Créditos" o un
   fichero `CREDITS` citando OPUS-MT (CC-BY 4.0) y Argos Translate (MIT).
2. **Voces Piper**: antes de poner una voz "a la venta" dentro de un pack,
   confirma en `rhasspy/piper-voices` que su licencia permite uso comercial.
   Si alguna no lo permite, sustitúyela por otra voz del mismo idioma o por
   eSpeak-NG.
3. **eSpeak-NG**: úsalo tal cual (binario). No lo compiles dentro de tu app.
4. Quedan **excluidos** por ser no comerciales: NLLB-200 y MMS-TTS (CC-BY-NC).

> Esto es una guía práctica, no asesoramiento legal. Para una comercialización
> seria, confirma cada licencia con tu asesor.

# Plantilla — Reels de prototipos GEPI

Flujo estándar usado en el Reel #01 (catálogos y precios). Sirve para los próximos prototipos (Conciliador #02, Caja Offline, etc.).

## Marca

| Token | Valor |
|---|---|
| Tinta | `#141413` |
| Papel | `#f4f4f1` |
| Tablero | `#161615` con grilla de puntos (`radial-gradient(rgb(255 255 255 / .075) 1px, transparent 1.2px)`, 18 px) |
| Ámbar (señal) | `#f5c84b`, **máximo 1 acento por pantalla** |
| Borde | `1px solid rgb(244 244 241 / .25)` |
| Tipografías | Schibsted Grotesk (títulos/texto) + Martian Mono (rótulos/datos) |
| Curva | `cubic-bezier(.16, 1, .3, 1)` |

- Cero sombras y cero degradados.

## Zonas seguras (1080×1920)

- **260 px arriba, 420 px abajo, 140 px a la derecha.**
- El margen derecho se aplica a textos y rótulos. La tarjeta de demo va centrada y simétrica en el eje de 1080 px.
- **Isotipo G blanco** (`gepi-simbolo-white.svg`): ~48 px, opacidad 60 %, arriba a la izquierda dentro de la zona segura durante la demo.

## Captura de la demo

- **Siempre vertical nativa 1080×1920 con Playwright:** viewport 540×960 con DPR 2, cuadro a cuadro en PNG a 30 fps (`page.screenshot`), unidos con ffmpeg.
  - **No** grabar en OBS horizontal ni escalar.
  - El screencast de CDP ignora el DPR y sale a 540×960.
  - Referencia: `reel-v2/grabar_demo.mjs`.
- Guardar los tiempos de cada evento en `obs_eventos.json` (pegado, click, respuesta, scrolls, quietos).
- **Verificar que no aparezcan términos internos de debug:** `distancia`, `umbral`, `guardrail`, `coseno`, `latencia`, `LLM`.
  - El grabador aborta si encuentra alguno.
  - Lo que no se pueda sacar de la app se tapa en el timeline.

## Edición

- **Pantalla dividida:** siempre persona ARRIBA y documento/PDF ABAJO.
  - Línea ámbar en el medio.
  - Subtítulos debajo de la línea, nunca sobre la cara.
- **Diferenciar visuales:**
  - Bloque de integración: línea punteada de 2 px + punto ámbar que viaja, sin flecha.
  - CTA final: pastilla plana (fondo tinta, borde ámbar 1 px con pulso de opacidad) con ícono de sobre, sin flecha.
- **Cierre:** fundido suave de cámara (escala 1.0 → 0.96) hacia placa de tablero con puntos de ~2,5 s con el logo.

## Video y audio final

- **Video:** 1080×1920, 30 fps CFR, H.264 `yuv420p` (rango TV; Remotion entrega `yuvj420p`, convertir en el mux).
- **Audio:** AAC 48 kHz estéreo.
  - Voz normalizada a **−14 LUFS**, pico **−1,0 dBFS** (loudnorm en dos pasadas + `alimiter`).
  - Audio de OBS: **mudo**.
  - SFX entre **−12 y −15 dBFS**, con el limitador activo.
  - **Sin música sintetizada.** Solo agregar música si hay un `.mp3` real libre de derechos.

## Pipeline (Reel #01)

1. `py out/timeline_v4.py` → `reel-v2/src/timeline.json`
2. `py out/preparar_v2.py` → subtítulos, SFX y mezcla (`tmp_v2/mezcla.wav`)
3. `npm run render` (en `out/reel-v2`) → `tmp_v2/video_mudo.mp4`
4. `py out/preparar_v2.py mux` → video final en `out/`

## Verificación

- Revisar con `ffprobe` el códec, la resolución, `yuv420p`, 30/1, la duración y el AAC 48 kHz.
- Medir la sonoridad con `ebur128` (−14 LUFS, pico −1 dBFS).
- Dejar capturas en `out/verify_final/`: demo, integración, CTA, placa y zooms de los detalles.

## Portadas

- 1080×1920, generadas con HTML + Playwright (`reel-v2/portadas.mjs`).
- Todo el texto y elemento clave va dentro del **cuadrado central 1080×1080 (y = 420 a 1500)** para que no se corte en la grilla del perfil. El script falla si algo queda afuera.
- **Rótulo superior:** Martian Mono, 22–24 px, opacidad 75 % (`PROTOTIPO · <TEMA>`).
- **Título:** Schibsted Grotesk Bold, 78–86 px, papel, con el ámbar solo en la frase clave.
  - No usar términos técnicos (p. ej. "RAG") en el título.
- **Isotipo G** chico en la esquina inferior del cuadrado central.
- Hacer dos variantes para comparar:
  - **A (producto):** recorte nítido de la respuesta en una tarjeta con borde 1 px.
  - **B (persona):** frame mirando a cámara, sin subtítulos ni ojos cerrados, en tarjeta `.retrato` con borde 1 px.

---
name: video-viral
description: 'Crea, evalúa, guioniza, produce y revisa videos cortos y episodios (30s–2:55 min) para TikTok, Instagram Reels y YouTube Shorts con una Fábrica de 6 Subagentes (outlier-hunter, scriptwriter, script-judge, video-producer, video-qc-director y launch-analyst). Incluye 7 estilos visuales (A–G): Dúo 3D, True-Crime 3D Low-Poly, POV Retro 1.ª Persona, 2D Noir en Remotion, Explainer 2D Karaoke con caja azul, Machinima 3D estilo Roblox y Motion & Art Suite.'
---
# Video Viral — Fábrica Multi-Agente de Videos Cortos (3D Low-Poly, POV Retro, 2D Noir, Explainer Karaoke y Motion Suite)

Esta skill crea, evalúa, guioniza, produce y valida videos verticales de alta retención (cortos de **30–60 s** o episodios por partes de **2:00–2:55 min**) listos para TikTok, Instagram Reels y YouTube Shorts en **7 estilos visuales**:

- **True-Crime / Historias Reales en 3D Low-Poly Flat-Shaded** *(referencia estética: `@moderniza.historias`)*
- **Relatos Cotidianos / Leyendas Urbanas en 3D Retro POV 1.ª Persona** *(referencia estética: `@chistorias.alch`)*
- **Historias de Suspenso 2D Noir por Partes en Remotion** *(referencia estética: `@darklabs1`)*
- **Dúo 3D en el Escritorio** *(referencia estética: `@daybi_ai`)*
- **Explainer 2D Flat con Captions Karaoke y Caja Azul** *(referencia estética: `@el_archivo_sagrado`)*
- **Machinima 3D estilo Roblox "En tu pueblo"** *(referencia estética: `@custerkbloxy`)*
- **Motion & Art Suite** *(tipografía cinética, pinturas animadas, dibujo trazo por trazo, collage documental, Blender, Manim, Three.js)*

Incluye **memoria anti-repetición** (`.video-viral/history.json`), **motor de Viral Score honesto (0–95%)**, **control de calidad visual obligatorio (`render-qc`)** y **generación de paquete de lanzamiento** (portada, caption, CTA y hashtags) — **100% local, sin dependencias de MCPs externos de publicación ni credenciales de redes sociales**.

---

## Regla de Arranque: Elegir Estilo Visual

Cuando el usuario ejecute `/video-viral` sin especificar el estilo visual, ofrece estos **7 modos**:

- **Opción A — Dúo 3D en el Escritorio (3D Low-Poly):** diálogo dinámico entre dos personajes frente a un escritorio, 2 pantallas intercambiables, post-it, tarjetas HUD y render `30 fps`.
- **Opción B — True-Crime / Historias Reales 3D Low-Poly (estilo `@moderniza.historias`):** casos reales (hackers, robos, estafas, investigaciones) en 3D low-poly flat-shaded con cámara continua, arcos de datos 3D, pantallas CRT/chats retro, badges superiores de fecha y subtítulos en mayúsculas blanco + amarillo.
- **Opción C — Relatos Cotidianos / Leyendas Urbanas 3D Retro POV 1.ª Persona (estilo `@chistorias.alch`):** micro-dramas y suspenso cotidiano en 1.ª persona (tiendita de abarrotes de noche con lluvia, barrio, anécdotas sobrenaturales) en 3D retro low-poly, subtítulos por color de personaje y revelación final en pantalla de celular.
- **Opción D — Historias de Suspenso 2D Noir por Partes (estilo `@darklabs1` en Remotion):** ficción o casos reales narrados en 2.ª persona (`tú`), paleta negro + rojo carmesí + papel blanco contrastado, UI diegética animada en **Remotion** y cierre en cliffhanger (`Parte 1 de 5`).
- **Opción E — Motion & Art Suite (Formato Libre):** tipografía cinética, pinturas animadas, dibujo trazo por trazo en código, collage de papel documental en Remotion, Blender 3D, Manim y efectos visuales en canvas/WebGL.
- **Opción F — Explainer 2D Flat con Captions Karaoke (estilo `@el_archivo_sagrado`):** relatos históricos/divulgativos de 1:30–2:10 min en ilustración vectorial plana (cielos degradados, pasto con matas, madera, planos azules), protagonista redondo recurrente, props animados y micro-cortes de 2–4 s. Captions arriba (18–28%), palabra activa blanca / resto gris 45%, y **caja azul de editor** (`#2F6FED`, 8 manijas + rotación) sobre palabras clave. Cierre en cliffhanger `"Parte 2"`.
- **Opción G — Machinima 3D estilo Roblox "EN TU PUEBLO" (estilo `@custerkbloxy`):** historia de ~1:50 con avatares R6 bloque (cara-decal), apertura en frío con desastre (tsunami), tarjeta de créditos negra (`Dirigido por / Protagonista / Absolutamente todo lo demás`), viñetas de sueños, montaje de paso del tiempo (calendario, reloj, polvo) y **giro meta**: la cámara se aleja y todo el pueblo es un set de grabación (`● REC`, pantalla verde, cartel `GANASTE`). Sin subtítulos; texto solo diegético.

---

## Plantilla 1: True-Crime / Historias Reales 3D Low-Poly (Opción B)

Úsala para casos reales verificados (robos, cibercrimen, estafas, historia moderna) de 45 s a 2:50 min:
- **Arte 3D Flat-Shaded Low-Poly (Blender / Three.js + Remotion):** geometría poligonal facetada sin texturas fotorrealistas (personajes low-poly con cabello en bloques, ojos circulares, cejas rectangulares; rascacielos, escritorios con monitor CRT, racks de servidores, casas suburbanas, patrullas nocturnas con torretas parpadeantes).
- **Cámara y Ritmo:** movimiento 3D continuo (inclinaciones contrapicadas entre edificios, paneos orbitales tras el personaje, zoom-in directo a pantallas CRT o chats IRC) + partículas/arcos emisivos 3D (tráfico de ataques, líneas de triangulación roja en mapa mundial). Cortes cada **1.5–3 s**.
- **Paleta Cyber-Thriller:** azul marino/carbón nocturno + **rojo/ámbar alerta** + **azul/morado eléctrico** + **verde neón** (terminal/LEDs) + **amarillo oro** (ventanas, badges y palabras clave).
- **UI Diegética y Badges:** recuadros superiores con borde amarillo marcando fecha/hito (ej. `7/2/2000 · YAHOO, FUERA DE SERVICIO`) + pantallas de terminal/chat retro en primer plano.
- **Subtítulos:** parte inferior-central, **MAYÚSCULAS NEGRITA** sans-serif geométrica con contorno negro grueso, ráfagas de **2–4 palabras**, texto base **blanco** con palabras de impacto en **amarillo/dorado**.

---

## Plantilla 2: Relatos Cotidianos / Leyendas Urbanas 3D Retro POV 1.ª Persona (Opción C)

Úsala para anécdotas de barrio, leyendas urbanas, suspenso paranormal o relatos cotidianos serializados:
- **Estilo Visual 3D Retro Low-Poly (POV 1.ª Persona):** animación 3D cartoon estilizada con sombreado plano (*"modo retro"*), ambientada en escenarios cotidianos reconocibles (tienda de abarrotes con cortina metálica medio abierta, lluvia vertical nocturna, letreros *"HOY NO FÍO, MAÑANA SÍ"*, caja registradora verde de 7 segmentos, productos en mostrador).
- **Movimiento y Cámara:** POV en 1.ª persona con gestos simples por keyframes + paneos suaves de cámara POV hacia un testigo lateral + primer plano de pantalla de celular al final.
- **Subtítulos Codificados por Color de Hablante:** centrados en tercio medio-inferior, sans-serif negrita con contorno negro grueso:
  - **Blanco:** Narrador POV (protagonista).
  - **Lila / Lavanda claro:** Personaje misterioso / visitante.
  - **Amarillo:** Testigo / segundo cliente.
- **Estructura Narrativa (4 actos + cliffhanger):**
  1. **Rutina cotidiana POV:** noche lluviosa, acción normal (cobrar productos, esperar camión, cerrar negocio).
  2. **Detalle inquietante / anacrónico:** el visitante paga o entrega algo imposible con una frase cálida pero helada (*"Tu abuelo siempre me las aceptó"*).
  3. **Pregunta del testigo:** paneo POV al testigo que rompe la normalidad (*"Oye… ¿y quién era la señora?"*).
  4. **Giro en pantalla de celular + CTA serializado:** el testigo muestra un chat vecinal con la prueba/esquela mientras el objeto imposible sigue sobre el mostrador → *"¿Qué harías tú? Sígueme para ver qué pasa…"*.

---

## Plantilla 3: Historias de Suspenso 2D Noir por Partes (Opción D)

Úsala para thrillers tecnológicos, casos reales documentados o ficción por partes (35 s cortos o **2:00–2:55 min** por episodio):
- **Motor:** **Remotion** (`1080×1920 @ 30fps`, física `spring()` e `interpolate()`, `<Audio>` sincronizado).
- **Narración en 2.ª persona (`tú`):** banner superior rojo (`PARTE X / TÍTULO`), paleta negro profundo + rojo carmesí neón + **documentos en papel blanco contrastado** (contratos, expedientes, borradores de noticia) + UI diegética (chats, alertas bancarias, mapas de nodos) + subtítulos progresivos gris→blanco en tercio superior + cliffhanger con pregunta de debate.

---

## Plantilla 4: Explainer 2D Flat + Captions Karaoke con Caja Azul (Opción F)

- **Medio:** SVG/React en **Remotion**, `1080×1920 @ 30 fps`. Sin IA generativa de video, sin 3D.
- **Paleta:** atardecer `#1F1247→#B83B35→#F49E4C`, día `#1E4C9C→#7FB5E6`, noche `#0E1530`, plano `#1A56B0`, cedro `#8C582B`, pasto `#2F5E2E–#4E7A34`, acento amarillo `#F2C94C`, X roja `#D92B2B`, selección `#2F6FED`.
- **Captions:** HTML overlay a `top≈330 px`, sans geométrica bold `72 px`, 1–6 palabras por tarjeta; palabra pronunciada `#FFF`, pendiente `rgba(255,255,255,.45)`; en palabras clave, caja azul translúcida con 8 manijas blancas + círculo de rotación.
- **Ritmo:** cambio de viñeta cada 2–4 s con hard cut + push-in lento (zoom `1 → 1.06`); props con animación propia (X que se dibuja, plano que se desenrolla, chispas doradas, lluvia).
- **Estructura:** hook con pregunta + dato contraintuitivo → *"para entenderlo hay que volver al principio"* → datos con comparaciones modernas (ej. `135 m = campo de fútbol`) → contraste sin herramientas modernas (X roja) → clímax con cita → cliffhanger `"Parte 2"`.
- **Voz:** `edge-tts` (por ejemplo `es-MX-JorgeNeural`) con `WordBoundary` usando `scripts/tts_palabras.py texto.txt salida.mp3 palabras.json [voz] [rate]` para obtener tiempos exactos por palabra.
- **Render:** `npx remotion render EstiloF out.mp4 --codec=h264 --crf=20 --concurrency=2`.
- **Anti-bug:** nunca dibujar captions como `<text>` SVG con ancho estimado (se enciman); usar siempre HTML `flex-wrap`.

---

## Plantilla 5: Machinima 3D estilo Roblox "En tu pueblo" (Opción G)

- **Medio:** Three.js + `RoundedBoxGeometry` (personajes R6: torso `2×2×1`, brazos/piernas `1×2×1`, cabeza cilíndrica con **cara-decal** de canvas: feliz/asustado/triste) renderizado cuadro por cuadro con **Playwright + SwiftShader** (funciona sin GPU) → `ffmpeg`. Se renderiza a `720×1280 @ 24 fps` y se escala a `1080×1920`.
- **Luz/colores:** cielo `#0A6FE0→#9FD2FF`, pasto `#3CD119` con franjas, casas `#F28C28/#7ED957/#C78DF0` con techo `#D9532F`, espuma de tsunami con esferas blancas `#E6EEF2` sobre pared `#0099CC`; luz hemisférica + direccional con sombras; tone mapping ACES.
- **Estructura (tiempo):** `0–3.5 s` desastre en frío → `3.5–7.3 s` tarjeta de créditos negra (gris `#B0B0B0` / nombres `#DCDCDC`) → viñetas de sueños → montaje paso del tiempo (calendario, reloj LED verde, polvo, cajón) → **pullback de grúa** que revela el set (truss, focos, pantalla verde `#00B814`, cámara `● REC`, cartel `GANASTE`) → final celebrando.
- **Sin subtítulos quemados.** Voz con tono cómico-melancólico (`scripts/tts_palabras.py`), música suave debajo.
- **Cuidados técnicos:** en versiones recientes de Three.js usar `PCFShadowMap` (no `PCFSoftShadowMap`); ocultar objetos por escena con flags de visibilidad dentro de una función determinista `window.render(t)`.

---

## Fábrica Multi-Agente (6 Subagentes con Gates Obligatorios)

Para producir videos de máxima retención sin puntos ciegos, `/video-viral` opera como una **línea de producción de 6 subagentes** coordinados (ver contratos JSON y prompts completos en `references/subagents_prompts.md`). Todos los archivos intermedios viven en `./<slug>/pipeline/`.

| # | Subagente | Qué hace | Salida / Gate |
| :-: | :--- | :--- | :--- |
| **1** | **`outlier-hunter`** | Investiga videos **outliers anormales** (`outlier_ratio >= 5×` sobre la mediana de su propio creador) en el nicho elegido (a partir de búsqueda web, navegador o métricas que entregue el usuario). Disecciona el patrón ganador en **5 capas**: *Outlier Ratio → Gancho 0–3s → Guion/Estructura → Visual/Cámara/Captions → Audio/Ritmo*. | `01_outlier_blueprint.json` (propone un tema NUEVO sin copiar el literal, verificado contra `history.json`). |
| **2** | **`scriptwriter`** | Toma el blueprint de capas + estilo (A–G) y escribe el guion escena por escena (locución exacta, 2 ganchos A/B, tiempos, visuales, props, palabras clave/caja azul, SFX y caption). | `02_script_vN.json` |
| **3** | **`script-judge`** | **Juez brutalmente honesto** (solo lectura). Evalúa el guion con el **Viral Score (0–95%)** y el checklist Anti-Slop / anti-repetición. **Si saca `< 85%` o falla cualquier regla crítica → `REHACER`** con fallos exactos de vuelta a `scriptwriter` *(bucle máx. 3 rondas)*. | `03_script_review_vN.json` (`APROBADO` o `REHACER`). |
| **4** | **`video-producer`** | Solo arranca tras `APROBADO`. Genera voz (`scripts/tts_palabras.py`), mezcla audio `-14 LUFS / -1.5 dBTP` (`48 kHz`), construye y renderiza el video `1080×1920 @ 30fps` en el motor del estilo (Remotion / Blender / Three.js) + contact sheet y 3 frames full-res. Aplica correcciones si QA lo rechaza. | `04_render_manifest.json` + `output/*.mp4` + `qc/*.png` |
| **5** | **`video-qc-director`** | **Revisor Visual y Corrector QA.** Valida `ffprobe` (`1080×1920`, `30 fps`, `h264/aac 48kHz`, sin negro al inicio) e inspecciona visualmente la contact sheet + frames full-res buscando captions solapados, placas desbordadas, clipping 3D, números inválidos o desincronización. **Si detecta cualquier fallo → `CORREGIR`** de vuelta a `video-producer` *(bucle máx. 3 rondas)*. | `05_qc_report_vM.json` (`LISTO` o `CORREGIR`). |
| **6** | **`launch-analyst`** | Solo arranca tras `LISTO`. Define el mejor frame de portada (`thumb_offset`), redacta caption + CTA + hashtags listos para copiar y cierra el *feedback loop* guardando `VV-XXX`, `outlier_ref` y aprendizajes en `.video-viral/history.json`. **No publica automáticamente en redes.** | `06_launch_pack.json` + actualización de `history.json`. |

### Reglas de Orquestación Multi-Agente
1. **Activar por defecto** cuando el usuario diga *"haz un video completo"*, *"usa los subagentes"*, *"busca un viral/outlier y haz el video"* o pida el pipeline completo. Si pide solo un guion suelto o un ajuste rápido, activa únicamente los subagentes necesarios *(Regla Zero-Bloat)*.
2. **Materialización:** al arrancar la fábrica, lee `references/subagents_prompts.md` e instancia los roles que necesites en la sesión (`outlier-hunter`, `scriptwriter`, `script-judge`, `video-producer`, `video-qc-director`, `launch-analyst`).
3. **Límite anti-bucle:** máximo **3 rondas** en `scriptwriter ↔ script-judge` y **3 rondas** en `video-producer ↔ video-qc-director`. Si tras 3 rondas no pasa el gate, escala al usuario con el reporte exacto para que decida.

---

## Principios Innegociables

1. **Cero repetición**: Consulta y actualiza siempre `.video-viral/history.json` antes de proponer o producir.
2. **Cero clichés quemados (Anti-Slop)**: Bloquea ideas genéricas y trivia repetida.
3. **Honestidad brutal en la puntuación (0–95%)**: Nunca infles el Viral Score; máximo 95%.
4. **Originalidad verificada**: Verifica datos reales y casos documentados antes de guionizar.
5. **Arranque Inmediato (0–2 s)**: Gancho visual + verbal desde el primer fotograma.
6. **Duración válida para plataformas**: Respeta siempre el máximo de **180 s (3:00 min)** en Reels, Shorts y TikTok (para episodios largos, apunta a **2:10–2:50 min**).
7. **Regla Zero-Bloat**: Activa solo las **1–3 herramientas** que ese video necesita.

---

## Stack Modular Bajo Demanda (100% Local / Open Source)

### I. Motores de Video, Personajes y Arte en Código
| Necesidad | Herramienta / Librería | Activar SOLO cuando... |
| :--- | :--- | :--- |
| **Composiciones React 1080×1920** | **Remotion** (`remotion`) | Composiciones React/TS con física `spring()`, subtítulos progresivos, UI diegética y render H.264/AAC. |
| **True-Crime / POV 3D Low-Poly** | **Blender** / **Three.js** + **Poly Haven** (CC0) | Escenas 3D flat-shaded con personajes low-poly, cámara continua y overlays UI. |
| **2D en Navegador a 60 fps** | **Pixi.js**, **Paper.js**, **Matter.js** | Escenas 2D pesadas, personajes vectoriales deformables o gags de física slapstick. |
| **Timeline y Transiciones** | **GSAP**, **Motion**, **Lottie-web** | Secuencias con timeline preciso, transiciones suaves o animaciones Lottie ligeras. |
| **Partículas y Post-Proceso 3D** | **Three.js**, `three.quarks`, `@react-three/postprocessing` | Humo, chispas, trails y efectos de imagen (bloom, glitch, aberración cromática). |
| **Ciencia / Matemáticas** | **Manim** | Gráficas matemáticas, ecuaciones animadas y explainers científicos. |

### II. Audio, Subtítulos y Control de Calidad
| Necesidad | Herramienta | Activar SOLO cuando... |
| :--- | :--- | :--- |
| **Voz IA con Timestamps por Palabra** | `edge-tts` (`scripts/tts_palabras.py`) | Locuciones con `WordBoundary` para sincronizar captions karaoke y cortes. |
| **Normalización de Audio** | `ffmpeg` (`loudnorm`) | Mezcla final a `-14 LUFS / -1.5 dBTP`, `48 kHz` estéreo. |
| **Subtítulos Automáticos (ASR)** | `faster-whisper` / `whisperX` | Transcribir locuciones propias y generar subtítulos alineados palabra por palabra. |
| **Assets Libres (CC0)** | **Openverse** / **Poly Haven** | Imágenes, texturas, HDRIs y audio con licencia libre. |
| **Efectos de Sonido en Código** | **ZzFX** | Boings, pops, zaps y sonidos UI generados en una línea sin descargar samples. |
| **Control de Calidad Obligatorio** | `ffprobe` + **Playwright** | Siempre antes de entregar (`0 errors, 0 warnings`): valida resolución, fps, audio y revisa frames reales. |

---

## Motor de Probabilidad de Viralidad (Viral Score 0–95%)

| Pilar | Peso | Qué evalúa |
| :--- | :---: | :--- |
| **1. Gancho 0–3 s (Scroll-Stop)** | 25% | Contraste visual + curiosidad o identificación en `< 1.5 s` |
| **2. Originalidad / Baja Saturación** | 20% | Idea, caso real o giro fresco no quemado |
| **3. Retención y Watch Time (>100%)** | 20% | Open-loop, cambios visuales cada 1.5–3 s, giro y bucle |
| **4. Impulso de Saves y Shares** | 20% | Guardable o compartible (*"mira este giro / historia"*) |
| **5. Claridad Instantánea (Sin Audio)** | 10% | Se entiende en 3 s con pantalla + subtítulos |
| **6. Comentarios Orgánicos** | 5% | Pregunta natural o debate en comentarios |

- **85% – 95% 🔥 Ganadora** *(nunca dar 96–100%)* | **75% – 84% ⚡ Muy Prometedora** | **55% – 74% 🟡 Riesgo** | **< 55% 🔴 Descartada**.

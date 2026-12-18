# Catálogo de Estilos Visuales (A–G)

Guías de dirección de arte, cámara, captions y estructura. Los estilos **F** y **G** incluyen plantillas en `templates/`; el **F** además es 100 % ejecutable con `scripts/run_pipeline.py`. Los demás son guías de producción (sin plantilla ejecutable).

> Los nombres de cuentas (`@...`) son solo referencias de inspiración de estilo. No copies guiones ni estructuras literales.

## Plantilla 1: True-Crime / Historias Reales 3D Low-Poly (Estilo `@moderniza.historias`)

Úsala para casos reales verificados (robos, cibercrimen, estafas, FBI, historia moderna) de 45s a 2:50 min:
- **Arte 3D Flat-Shaded Low-Poly (Blender / Three.js + Remotion):** geometría poligonal facetada sin texturas fotorrealistas (personajes low-poly con cabello en bloques, ojos circulares, cejas rectangulares, sudadera/camisa/chamarra `FBI`; rascacielos, escritorios con monitor CRT, racks de servidores, casas suburbanas, patrullas nocturnas con torretas parpadeantes).
- **Cámara y Ritmo:** movimiento 3D continuo (inclinaciones contrapicadas entre edificios, paneos orbitales tras el personaje, zoom-in directo a pantallas CRT o chats IRC) + partículas/arcos emisivos 3D (tráfico de ataques, líneas de triangulación roja en mapa mundial). Cortes cada **1.5–3s**.
- **Paleta Cyber-Thriller:** azul marino/carbón nocturno + **rojo/ámbar alerta** (ataques, rastreo FBI) + **azul/morado eléctrico** + **verde neón** (terminal/LEDs) + **amarillo oro** (ventanas, badges y palabras clave).
- **UI Diegética y Badges:** recuadros superiores con borde amarillo marcando fecha/hito (ej. `7/2/2000 · YAHOO, FUERA DE SERVICIO`, `LO DELATÓ SU EGO`) + pantallas de terminal/chat retro en primer plano.
- **Subtítulos:** parte inferior-central, **MAYÚSCULAS NEGRITA** sans-serif geométrica con contorno negro grueso, ráfagas de **2–4 palabras**, texto base **blanco** con palabras de impacto en **amarillo/dorado**.

---

## Plantilla 2: Relatos Cotidianos / Leyendas Urbanas 3D Retro POV 1.ª Persona (Estilo `@chistorias.alch`)

Úsala para anécdotas de barrio, leyendas urbanas, suspenso paranormal o relatos cotidianos serializados:
- **Estilo Visual 3D Retro Low-Poly (POV 1.ª Persona):** animación 3D cartoon estilizada con sombreado plano (*"modo retro"*), ambientada en escenarios cotidianos reconocibles (tienda de abarrotes con cortina metálica medio abierta, lluvia vertical nocturna, letreros *"HOY NO FÍO, MAÑANA SÍ"*, caja registradora verde de 7 segmentos, productos en mostrador).
- **Movimiento y Cámara:** POV en 1.ª persona con gestos simples por keyframes (manos alcanzando el mostrador, monedero, bolsa translúcida) + paneos suaves de cámara POV hacia un testigo lateral + primer plano de pantalla de celular al final.
- **Subtítulos Codificados por Color de Hablante:** centrados en tercio medio-inferior, sans-serif negrita con contorno negro grueso:
  - **Blanco:** Narrador POV (protagonista).
  - **Lila / Lavanda claro:** Personaje misterioso / visitante.
  - **Amarillo:** Testigo / segundo cliente.
- **Estructura Narrativa (4 actos + cliffhanger):**
  1. **Rutina cotidiana POV:** noche lluviosa, acción normal (cobrar productos, esperar camión, cerrar negocio).
  2. **Detalle inquietante / anacrónico:** el visitante paga o entrega algo imposible (ej. monedas antiguas de \$1,000) con una frase cálida pero helada (*"Tu abuelo siempre me las aceptó"*).
  3. **Pregunta del testigo:** paneo POV al testigo que rompe la normalidad (*"Oye… ¿y quién era la señora?"*).
  4. **Giro en pantalla de celular + CTA serializado:** el testigo muestra un grupo de WhatsApp vecinal con la prueba/esquela (*"DESCANSE EN PAZ"*) mientras el objeto imposible sigue sobre el mostrador → *"¿Qué harías tú? Sígueme para ver qué pasa…"*.

---

## Plantilla 3: Historias de Suspenso 2D Noir por Partes (Estilo `@darklabs1` en Remotion)

Úsala para thrillers tecnológicos, casos reales documentados o ficción por partes (35s cortos o **2:00–2:55 min** por episodio):
- **Motor:** **Remotion** (`tu proyecto Remotion`, `1080×1920 @ 30fps`, física `spring()` e `interpolate()`, `<Audio>` sincronizado).
- **Narración en 2.ª persona (`tú`):** banner superior rojo (`PARTE X / TÍTULO`), paleta negro profundo + rojo carmesí neón + **documentos en papel blanco contrastado** (contratos, expedientes DOJ/FBI, borradores de noticia) + UI diegética (chats, alertas bancarias, mapas de nodos) + subtítulos progresivos gris→blanco en tercio superior + cliffhanger con pregunta de debate.

---

## Plantilla 4: Explainer 2D Flat + Captions Karaoke con Caja Azul (Estilo F, `@el_archivo_sagrado`)

- **Medio:** SVG/React en **Remotion** (`tu proyecto Remotion`), 1080×1920 @30 fps. Sin IA de video, sin 3D.
- **Paleta:** atardecer `#1F1247→#B83B35→#F49E4C`, día `#1E4C9C→#7FB5E6`, noche `#0E1530`, plano `#1A56B0`, cedro `#8C582B`, pasto `#2F5E2E–#4E7A34`, acento amarillo `#F2C94C`, X roja `#D92B2B`, selección `#2F6FED`.
- **Captions:** HTML overlay a `top≈330 px`, sans geométrica bold 72 px, 1–6 palabras por tarjeta; palabra pronunciada `#FFF`, pendiente `rgba(255,255,255,.45)`; en palabras clave caja azul translúcida con 8 manijas blancas + círculo de rotación (ver `Caption` en la plantilla).
- **Ritmo:** cambio de viñeta cada 2–4 s con hard cut + push-in lento (zoom 1→1.06); props con animación propia (X que se dibuja, plano que se desenrolla, chispas doradas, lluvia).
- **Estructura:** hook con pregunta + dato contraintuitivo → "para entenderlo hay que volver al principio" → datos con comparaciones modernas (135 m = campo de fútbol) → sin herramientas modernas (X roja) → clímax con versículo/cita → cliffhanger "Parte 2".
- **Voz:** `edge-tts` `es-MX-JorgeNeural` con `WordBoundary` → `scripts/tts_palabras.py texto.txt salida.mp3 palabras.json [voz] [rate]` da tiempos por palabra para sincronizar captions y escenas.
- **Plantilla lista:** `templates/estilo-f-remotion/EstiloF.tsx` (copiar a `remotion-studio/src/`, mp3 en `public/estiloF.mp3`, JSON de palabras en `src/estiloF_words.json`, registrar `<Composition id="EstiloF" …/>` en `Root.tsx`). Ajustar `SIZES` (palabras por tarjeta), `BOX` (palabras con caja) y `SC` (tiempos de escena).
- **Render:** `cd tu proyecto Remotion && npx remotion render EstiloF out.mp4 --codec=h264 --crf=20 --concurrency=2`.
- **Anti-bug:** nunca dibujar captions como `<text>` SVG con ancho estimado (se encima); usar HTML flex-wrap.

## Plantilla 5: Machinima Roblox 3D "En tu pueblo" (Estilo G, `@custerkbloxy`)

- **Medio:** three.js + RoundedBox (personajes R6: torso 2×2×1, brazos/piernas 1×2×1, cabeza cilíndrica con **cara-decal** de canvas: feliz/asustado/triste) renderizado con **Playwright + SwiftShader** (sin GPU) → ffmpeg. Plantilla: `templates/estilo-g-roblox/scene.html` + `render.mjs` (copiar a una carpeta, ajustar rutas `root`/`three`). Se renderiza a 720×1280 @24 fps y se escala a 1080×1920.
- **Luz/colores:** cielo `#0A6FE0→#9FD2FF`, pasto `#3CD119` con franjas, casas `#F28C28/#7ED957/#C78DF0` con techo `#D9532F`, espuma de tsunami = esferas blancas `#E6EEF2` sobre pared `#0099CC`; hemisférica + direccional con sombras; tone mapping ACES.
- **Reparto:** Cúster (blanco, gorro verde `#0A8A1F`, corbata roja), cantante rosa `#D81B8A`, futbolista #7 (camiseta rayada `#168339`/blanco, short rojo), artista (boina roja, overol morado), extras de colores.
- **Estructura (tiempo):** 0–3.5 s desastre en frío → 3.5–7.3 s tarjeta de créditos negra (gris `#B0B0B0` / nombres `#DCDCDC`) → viñetas de sueños (marcador `1 - 0` dorado) → montaje paso del tiempo (calendario `ENERO`, reloj LED verde, polvo, cajón) → **pullback de grúa** que revela set (truss, focos, pantalla verde `#00B814`, cámara `● REC`, cartel `GANASTE`) → final con pueblo celebrando. Caption de post: `EN TU PUEBLO 🤔`.
- **Sin subtítulos quemados.** Voz con tono cómico-melancólico (`tts_palabras.py`), música suave debajo.
- **Cuidados:** `PCFSoftShadowMap` ya no existe en three reciente (usa PCF); 1 s/frame aprox. en 2 CPUs → 28 s ≈ 12 min; ocultar objetos por escena con flags de visibilidad en `window.render(t)` (función determinista de `t`).

---

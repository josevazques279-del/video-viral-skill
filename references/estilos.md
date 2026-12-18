# Catálogo Completo de Estilos Visuales (A–G + Clips IA)

Guías de dirección de arte, cámara, captions, estructura y pipelines ejecutables para todos los modos de `/video-viral`.
- **100 % ejecutables hoy:** **Estilo A (Dúo con imágenes IA + lip-sync)**, **Estilo F (Explainer 2D Flat + caja azul karaoke)** y **Modo Clips IA Generativa**.
- **Plantillas incluidas:** Remotion para **Estilo A** (`templates/estilo-a-duo/`) y **Estilo F** (`templates/estilo-f-remotion/`), y Three.js + Playwright para **Estilo G** (`templates/estilo-g-roblox/`).
- **Guías de dirección completas:** **Estilo B**, **Estilo C**, **Estilo D** y **Estilo E (Motion & Art Suite)**.

> Los nombres de cuentas (`@...`) son solo referencias de inspiración de estilo. No copies guiones ni estructuras literales.

---

## Estilo A — Dúo Animado con Imágenes IA + Lip-Sync (`@daybi_ai` / Nano Banana Puppets)

Diálogo ágil entre **2 personajes** (**TÚ** humano a la izquierda + **IA** robot/mascota a la derecha) con **imágenes generadas por IA estilo 3D Pixar / Clay**, recortadas a sprites transparentes (`prep_puppets.py`), animadas con **lip-sync por visemas** (Rhubarb Lip Sync o envolvente RMS), rebote del robot sincronizado a su voz, tarjeta HUD superior y subtítulos karaoke por hablante.

### 1. Cómo crear tus propias imágenes con IA (Nano Banana / Imagen / Flux)
Genera 5 imágenes coherentes (1 fondo vacío + 4 sprites sobre fondo verde chroma sólido `#00FF00` para recortar sin artefactos):
- **Fondo (`bg_desk.jpg`, 9:16):** *"3D Pixar-style cozy nighttime coding studio desk, empty desk without characters, glowing iMac monitor showing colorful code, yellow sticky note on desk, soft cyan and violet rim light, warm desk lamp, 9:16 vertical."*
- **Humano normal (`human_idle`, 3:4):** *"3D Pixar/clay stylized young developer with glasses and black hoodie with white drawstrings, waist-up, facing slightly right, neutral closed smile, studio lighting, isolated on solid flat pure chroma green background #00FF00, no shadows on background."*
- **Humano sorprendido (`human_shock`, 3:4):** misma ficha visual fija, manos a la cabeza / expresión de shock, fondo `#00FF00`.
- **Humano riendo (`human_laugh`, 3:4):** misma ficha visual fija, risa natural, fondo `#00FF00`.
- **Mascota IA (`claude` / `ai`, 1:1):** *"3D Pixar/clay cute cubic AI robot mascot with glowing white eyes, cyan-violet chest emblem, floating orbital ring, isolated on solid flat pure chroma green background #00FF00."*

### 2. Recortar sprites y borrar boca estática (`scripts/prep_puppets.py`)
```bash
# Quitar fondo verde #00FF00 en lote
python3 scripts/prep_puppets.py --input-dir ./raw_ai_images --output-dir ./my_sprites

# Crear versión sin boca estática para lip-sync por visemas
python3 scripts/prep_puppets.py \
  --input ./raw_ai_images/human_idle.jpg \
  --output ./my_sprites/human_idle_nomouth.png \
  --erase-mouth 0.445,0.342,0.085,0.032
```

### 3. Composición calibrada, monitor vivo y render (`scripts/render_estilo_a_duo.py`)
El repo ya incluye el set de sprites 3D estilo Pixar en `templates/estilo-a-duo/sprites/` con encuadre calibrado a `bg_desk.jpg` (`1080×1920 @ 30fps`):
- **Humano (`TÚ`) sentado en la silla derecha:** `HUMAN_TARGET_H_FRAC=0.36`, `cx=0.77`, `bottom=0.81`, sombra suave `(0.77*W, 0.745*H)` radios `(0.135*W, 0.022*H)`. Mantiene el sprite sentado (`human_idle_nomouth.png`) todo el video animando solo lip-sync + bob/escala leve (salvo `--allow-standing-poses`).
- **Mascota IA (`Claude`) apoyada en la mesa izquierda-centro:** `AI_TARGET_H_FRAC=0.145`, `cx=0.285`, `bottom=0.678`, sombra suave `(0.285*W, 0.670*H)` radios `(0.088*W, 0.014*H)`, *squash & stretch* sincronizado al RMS de su voz.
- **Monitor iMac vivo (`600×440`) en perspectiva exacta:** deformado sobre `(258,761)`, `(597,782)`, `(606,1020)`, `(272,1062)` con el mismo `zoom` del fondo y reflejo diagonal sutil (`alpha ~16`). Configurable por turno con `screen_mode`: `error`, `terminal`, `checklist`, `progress`, `player`, `summary`, `cta` o `code`.
- **Voz real y mezcla limpia:** nunca usar `--mock-tts` en el render final; 2 voces reales (`edge-tts`), recorte de silencios iniciales, música lo-fi con *sidechain ducking* y normalización `-14 LUFS / -1.5 dBTP` (`48 kHz`).
- **HUD sin emojis rotos + subtítulos seguros:** saneamiento automático de emojis para DejaVu/Liberation y subtítulos karaoke en `y ≈ 0.815 * H`.
- **Verificación visual obligatoria:**
```bash
# 1. Vista previa de encuadre antes del render completo
python3 scripts/render_estilo_a_duo.py \
  --dialogue examples/demo_estilo_a_duo/dialogue.json \
  --out-dir ./duo_out --preview-only

# 2. Render completo con 2 voces reales + sidechain ducking + QC automático
python3 scripts/render_estilo_a_duo.py \
  --dialogue examples/demo_estilo_a_duo/dialogue.json \
  --out-dir ./duo_out \
  --history .video-viral/history.json
```
- Inspecciona `duo_out/preview_frame.png` y `duo_out/qc/contact_sheet.png` para confirmar `LISTO` con 0 defectos.
- **Opcional Remotion:** `render_estilo_a_duo.py` exporta `duo_timeline.json`, `duo_motion.json` y `audio/master.wav` compatibles con `templates/estilo-a-duo/DuoPuppet.tsx`.

---

## Estilo B — True-Crime / Historias Reales 3D Low-Poly (`@moderniza.historias`)

Úsalo para casos reales verificados (robos, cibercrimen, estafas, FBI, historia moderna) de 45s a 2:50 min:
- **Arte 3D Flat-Shaded Low-Poly (Blender / Three.js + Remotion):** geometría poligonal facetada sin texturas fotorrealistas (personajes low-poly con cabello en bloques, ojos circulares, cejas rectangulares, sudadera/camisa/chamarra `FBI`; rascacielos, escritorios con monitor CRT, racks de servidores, casas suburbanas, patrullas nocturnas con torretas parpadeantes).
- **Cámara y Ritmo:** movimiento 3D continuo (inclinaciones contrapicadas entre edificios, paneos orbitales tras el personaje, zoom-in directo a pantallas CRT o chats IRC) + partículas/arcos emisivos 3D (tráfico de ataques, líneas de triangulación roja en mapa mundial). Cortes cada **1.5–3s**.
- **Paleta Cyber-Thriller:** azul marino/carbón nocturno + **rojo/ámbar alerta** (ataques, rastreo FBI) + **azul/morado eléctrico** + **verde neón** (terminal/LEDs) + **amarillo oro** (ventanas, badges y palabras clave).
- **UI Diegética y Badges:** recuadros superiores con borde amarillo marcando fecha/hito (ej. `7/2/2000 · YAHOO, FUERA DE SERVICIO`, `LO DELATÓ SU EGO`) + pantallas de terminal/chat retro en primer plano.
- **Subtítulos:** parte inferior-central, **MAYÚSCULAS NEGRITA** sans-serif geométrica con contorno negro grueso, ráfagas de **2–4 palabras**, texto base **blanco** con palabras de impacto en **amarillo/dorado**.

---

## Estilo C — Relatos Cotidianos / Leyendas Urbanas 3D Retro POV 1.ª Persona (`@chistorias.alch`)

Úsalo para anécdotas de barrio, leyendas urbanas, suspenso paranormal o relatos cotidianos serializados:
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

## Estilo D — Historias de Suspenso 2D Noir por Partes en Remotion (`@darklabs1`)

Úsalo para thrillers tecnológicos, casos reales documentados o ficción por partes (35s cortos o **2:00–2:55 min** por episodio):
- **Motor:** **Remotion** (`1080×1920 @ 30fps`, física `spring()` e `interpolate()`, `<Audio>` sincronizado).
- **Narración en 2.ª persona (`tú`):** banner superior rojo (`PARTE X / TÍTULO`), paleta negro profundo + rojo carmesí neón + **documentos en papel blanco contrastado** (contratos, expedientes DOJ/FBI, borradores de noticia) + UI diegética (chats, alertas bancarias, mapas de nodos) + subtítulos progresivos gris→blanco en tercio superior + cliffhanger con pregunta de debate.

---

## Estilo E — Motion & Art Suite (Formato Libre)

Para piezas fuera de las plantillas A–D/F/G, activa únicamente las **1–3 herramientas** que ese video necesita (Regla Zero-Bloat):

| Necesidad | Motor / Skill recomendada | Cuándo usarla |
| :--- | :--- | :--- |
| **Motion Graphics & Texto Cinético** | `bang-motion`, `gsap`, `motion` | Openers, promos, bumpers, tipografía cinética y explainers en navegador. |
| **Pinturas Animadas (35 estilos)** | `huashu-art-motion` | Escenas convertidas en pinturas en movimiento en código (óleo, acuarela, Bauhaus, pixel art). |
| **Dibujo Trazo por Trazo (83 estilos)** | `claude-drawing-skill`, `line-art-animation` | Ilustraciones que se dibujan solas trazo a trazo en código sin modelo de imagen. |
| **Collage Documental (Vox)** | `vox-director` o Remotion | Videos documentales estilo recorte de papel con voz + música. |
| **Cortos y Promos de Producto** | `lemo-opuscar`, `video-shotcraft` | Cortos cinematográficos en código o promos con shot cards y beat sync. |
| **Ciencia, Física y Pixel VFX** | `manim`, `pixelfx`, `matter-js`, `three.quarks` | Gráficas matemáticas, VFX pixel art, física 2D/3D y partículas. |
| **Diagramas e Isométricos** | `anatomy`, `anatomy-reveal`, `hairline-create` | Despieces de productos, figuras técnicas isométricas interactivas y renders de reveal. |

---

## Estilo F — Explainer 2D Flat + Captions Karaoke con Caja Azul (`@el_archivo_sagrado`)

- **Ejecutable 100 %:** `python3 scripts/run_pipeline.py --script examples/demo_estilo_f/script.json --out-dir ./out`
- **Plantilla Remotion:** `templates/estilo-f-remotion/EstiloF.tsx` (SVG/React en Remotion, 1080×1920 @ 30fps).
- **Paleta:** atardecer `#1F1247→#B83B35→#F49E4C`, día `#1E4C9C→#7FB5E6`, noche `#0E1530`, plano `#1A56B0`, cedro `#8C582B`, pasto `#2F5E2E–#4E7A34`, acento amarillo `#F2C94C`, X roja `#D92B2B`, selección `#2F6FED`.
- **Captions:** overlay a `top≈330 px`, sans geométrica bold 72 px, 1–6 palabras por tarjeta; palabra pronunciada `#FFF`, pendiente `rgba(255,255,255,.45)`; en palabras clave **caja azul de editor** (`#2F6FED`, 8 manijas blancas + círculo de rotación).
- **Ritmo:** cambio de viñeta cada 2–4 s con hard cut + push-in lento (zoom 1→1.06); props con animación propia (X roja, plano, checklist).
- **Voz:** `edge-tts` `es-MX-JorgeNeural` con `WordBoundary` (`scripts/tts_palabras.py`).
- **Anti-bug:** nunca dibujar captions como `<text>` SVG con ancho estimado (se encima); usar HTML flex-wrap o medición exacta de líneas.

---

## Estilo G — Machinima Roblox 3D "En tu pueblo" (`@custerkbloxy`)

- **Medio:** `three.js` + `RoundedBox` (personajes R6: torso 2×2×1, brazos/piernas 1×2×1, cabeza cilíndrica con **cara-decal** de canvas: feliz/asustado/triste) renderizado con **Playwright + SwiftShader** (sin GPU) → `ffmpeg`.
- **Plantilla:** `templates/estilo-g-roblox/scene.html` + `render.mjs` (renderiza a 720×1280 @ 24 fps y escala a 1080×1920).
- **Luz/colores:** cielo `#0A6FE0→#9FD2FF`, pasto `#3CD119` con franjas, casas `#F28C28/#7ED957/#C78DF0` con techo `#D9532F`, espuma de tsunami = esferas blancas `#E6EEF2` sobre pared `#0099CC`; hemisférica + direccional con sombras; tone mapping ACES.
- **Estructura:** 0–3.5 s desastre en frío → 3.5–7.3 s tarjeta de créditos negra → viñetas de sueños (marcador `1 - 0` dorado) → montaje paso del tiempo (calendario, reloj LED verde) → **pullback de grúa** que revela set (`● REC`, pantalla verde `#00B814`, cartel `GANASTE`) → final con pueblo celebrando.
- **Sin subtítulos quemados.** Texto solo diegético.

---

## Modo Clips IA Generativa (`9:16` — Veo / Google Flow / Kling / Sora)

- **Ejecutable 100 %:** `scripts/concat_clips.py --plan 04_clips_plan.json --out output/final.mp4`
- Ficha visual fija (`character_bible`), clips de 6–10 s encadenando último fotograma → primer fotograma del clip siguiente, normalización `1080×1920 @ 30fps`, ducking de música y `-14 LUFS / -1.5 dBTP`.

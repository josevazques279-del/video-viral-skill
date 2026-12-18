---
name: video-viral
description: 'Skill ejecutable (v3.2) para planear, guionizar, renderizar y validar videos cortos verticales (30s–2:55 min) con todos los 7 estilos (A–G) + Modo Clips IA: Estilo A Dúo Animado con imágenes IA + lip-sync (ejecutable + plantilla Remotion), Estilo B True-Crime 3D Low-Poly, Estilo C POV Retro 1.ª Persona, Estilo D Suspenso 2D Noir Remotion, Estilo E Motion & Art Suite, Estilo F Explainer 2D Flat + Captions Karaoke caja azul (ejecutable + plantilla Remotion), Estilo G Machinima Roblox 3D (plantilla Three.js) y Clips IA Generativa (Veo/Kling/Sora). Incluye QC automatizado con ffprobe, rúbrica calibrada (0–95%), historial anti-repetición y ejecución en sesión única o con subagentes.'
---
# Video Viral (v3.2) — Flujo Completo de Videos Cortos Verticales (Estilos A–G + Clips IA)

Esta skill guía y ejecuta la producción de videos verticales (`1080×1920 @ 30fps`, de **30 s a 2:55 min**) con **producción local y servicios opcionales en la nube** (el renderizado, ensamblaje, historial y control de calidad corren en tu máquina; `edge-tts` es un servicio opcional en la nube de Microsoft que recibe el texto de la locución).

**No incluye** secretos, credenciales ni MCPs de publicación automática en redes sociales.

---

## Regla de Arranque: Elegir Estilo Visual (7 Modos A–G + Clips IA)

Cuando el usuario ejecute `/video-viral` sin especificar el estilo visual, ofrece estos **modos** (guías completas en [`references/estilos.md`](references/estilos.md)):

| Estilo | Modo | Soporte en este repo |
| :-: | :--- | :--- |
| **A** | **Dúo Animado con Imágenes IA + Lip-Sync** (TÚ + IA, estilo `@daybi_ai` / Nano Banana Puppets) | **Ejecutable** (`scripts/prep_puppets.py` + `scripts/render_estilo_a_duo.py`) + sprites listos y plantilla Remotion (`templates/estilo-a-duo/`) |
| **B** | **True-Crime / Historias Reales 3D Low-Poly** (estilo `@moderniza.historias`) | Guía de dirección completa |
| **C** | **Relatos Cotidianos / Leyendas Urbanas 3D Retro POV 1.ª Persona** (estilo `@chistorias.alch`) | Guía de dirección completa |
| **D** | **Historias de Suspenso 2D Noir por Partes** (estilo `@darklabs1`, Remotion) | Guía de dirección completa |
| **E** | **Motion & Art Suite (Formato Libre)** (tipografía cinética, pinturas animadas, dibujo trazo por trazo, collage Vox, Manim, pixel VFX, isométricos) | Guía de orquestación Zero-Bloat |
| **F** | **Explainer 2D Flat + Captions Karaoke con caja azul `#2F6FED`** (estilo `@el_archivo_sagrado`) | **Ejecutable** (`scripts/run_pipeline.py`) + plantilla Remotion (`templates/estilo-f-remotion/`) |
| **G** | **Machinima Roblox 3D "En tu pueblo"** (estilo `@custerkbloxy`) | Plantilla Three.js + Playwright (`templates/estilo-g-roblox/`) |
| **Clips IA** | **Clips IA Generativa (`9:16` — Veo / Google Flow / Kling / Sora)** | **Ejecutable** (`scripts/concat_clips.py`) |

Todos los estilos pasan por las mismas 6 etapas, el mismo QC (`scripts/qc_check.py`) y el mismo historial anti-repetición (`.video-viral/history.json`).

---

## Modos de Ejecución (Sesión Única vs. Subagentes)

No todos los agentes soportan crear subagentes. Esta skill define **dos modos equivalentes** que producen los mismos artefactos en `./<slug>/pipeline/`:

1. **Modo 1 — Sesión única secuencial (por defecto / universal):** el agente ejecuta las 6 etapas **en orden dentro de la misma sesión**, escribiendo cada archivo JSON y aplicando los mismos criterios de rechazo/corrección, **sin fingir que delegó trabajo a otros agentes**.
2. **Modo 2 — Multi-agente (opcional):** solo si el entorno soporta subagentes (`define_subagent` / `invoke_subagent`) y el usuario lo pide, se delega cada etapa a su rol (`references/subagents_prompts.md`).

### Las 6 Etapas del Flujo

| # | Etapa / Rol | Qué hace | Salida / Gate |
| :-: | :--- | :--- | :--- |
| **1** | **Investigación (`outlier-hunter`)** | Revisa `.video-viral/history.json` para evitar repetición y analiza principios abstractos de ritmo/gancho en el nicho (sin copiar guiones ni estructuras literales). | `01_research_brief.json` |
| **2** | **Guion (`scriptwriter`)** | Redacta el guion escena por escena con 2 ganchos A/B, `verified_facts` con `source_url`, `dramatization_notes`, props visuales y palabras clave. | `02_script_vN.json` |
| **3** | **Evaluación editorial (`script-judge`)** | Evalúa con la **Rúbrica calibrada de potencial creativo (0–95%)** (`references/subagents_prompts.md`) y audita fuentes. Si saca `< 85%` o falta fuente verificable → `REHACER` *(máx. 3 rondas)*. | `03_script_review_vN.json` (`APROBADO` / `REHACER`) |
| **4** | **Producción (`video-producer`)** | Solo arranca tras `APROBADO`. Ejecuta `scripts/render_estilo_a_duo.py` (Estilo A), `scripts/run_pipeline.py` (Estilo F), `scripts/concat_clips.py` (Clips IA) o el motor del estilo elegido (B/C/D/E/G). | `output/final.mp4` |
| **5** | **Control de calidad (`video-qc-director`)** | Ejecuta `scripts/qc_check.py` (archivos, resolución, fps, códecs, audio, duración y luma inicial) y genera `contact_sheet.png` + 3 frames clave para inspección visual manual. | `05_qc_report.json` (`LISTO` / `CORREGIR`, máx. 3 rondas) |
| **6** | **Paquete de lanzamiento (`launch-analyst`)** | Solo arranca tras `LISTO`. Extrae portada, redacta caption + CTA + hashtags para subida manual y confirma el registro `VV-XXX` en `.video-viral/history.json`. | `06_launch_pack.json` + `history.json` |

---

## Flujo 1: Estilo A Ejecutable — Dúo con Imágenes IA + Lip-Sync (`render_estilo_a_duo.py`)

Permite producir videos tipo **TÚ + IA** con imágenes 3D estilo Pixar/Clay generadas por IA (Nano Banana / Imagen / Flux), recortadas a sprites transparentes y animadas con lip-sync, 2 voces distintas, rebote del robot IA, tarjeta HUD superior y subtítulos karaoke por hablante:

1. **Generar imágenes nuevas (opcional):** si quieres personajes o fondos personalizados, genera 1 fondo vacío `9:16` (`bg_desk.jpg`) y los personajes sobre fondo verde chroma sólido `#00FF00` (prompts exactos en [`references/estilos.md`](references/estilos.md#estilo-a--dúo-animado-con-imágenes-ia--lip-sync-daybi_ai--nano-banana-puppets)) y recórtalos con:
```bash
python3 scripts/prep_puppets.py --input-dir ./raw_ai --output-dir ./my_sprites
python3 scripts/prep_puppets.py \
  --input ./raw_ai/human_idle.jpg \
  --output ./my_sprites/human_idle_nomouth.png \
  --erase-mouth 0.445,0.342,0.085,0.032
```
2. **Verificación visual obligatoria antes del render completo** (`--preview-only`):
```bash
# Genera preview_frame.png (1080x1920) para verificar que TÚ está sentado en la silla,
# Claude apoyado en la mesa y la pantalla del iMac alineada al marco
python3 scripts/render_estilo_a_duo.py \
  --dialogue examples/demo_estilo_a_duo/dialogue.json \
  --out-dir ./duo_out \
  --preview-only
```
3. **Renderizar y validar con voces reales** (NUNCA uses `--mock-tts` en el render final; `--mock-tts` es exclusivo para pruebas offline):
```bash
# Completo 1080x1920 @ 30fps con 2 voces reales edge-tts, sidechain ducking, -14 LUFS,
# monitor iMac vivo por screen_mode y QC automático (contact_sheet.png + 05_qc_report.json)
python3 scripts/render_estilo_a_duo.py \
  --dialogue examples/demo_estilo_a_duo/dialogue.json \
  --out-dir ./duo_out \
  --history .video-viral/history.json
```
   - **Valores por defecto calibrados a `bg_desk.jpg`:** humano (`TÚ`) siempre sentado en la silla derecha (`h=0.36`, `cx=0.77`, `bottom=0.81`) con sombra de contacto; mascota IA (`Claude`) apoyada en la mesa izquierda-centro (`h=0.145`, `cx=0.285`, `bottom=0.678`) con sombra y *squash & stretch* por RMS; monitor iMac vivo (`600×440`) deformado en perspectiva con el mismo zoom del fondo y reflejo diagonal sutil (`screen_mode`: `error`, `terminal`, `checklist`, `progress`, `player`, `summary`, `cta`, `code`); pastillas HUD saneadas sin emojis rotos y subtítulos karaoke en `y ≈ 0.815 * H`.
   - Al terminar, inspecciona `duo_out/qc/contact_sheet.png` y confirma `LISTO` con 0 defectos en `duo_out/05_qc_report.json`.
4. **Render opcional en Remotion:** `render_estilo_a_duo.py` exporta `duo_timeline.json`, `duo_motion.json` y `audio/master.wav` compatibles directamente con `templates/estilo-a-duo/DuoPuppet.tsx` (visemas SVG clay-shaded + monitor con perspectiva).

---

## Flujo 2: Estilo F Ejecutable (Explainer 2D Flat + Captions Karaoke)

Con un guion válido (`script.json`), todo el pipeline técnico corre con un solo comando:

```bash
# Completo (voz con edge-tts en la nube de Microsoft + música opcional con ducking)
python3 scripts/run_pipeline.py \
  --script examples/demo_estilo_f/script.json \
  --out-dir ./demo_out \
  --music ./musica_fondo.mp3 \
  --history .video-viral/history.json

# Modo prueba sin internet (audio sintético local, no envía texto a terceros)
python3 scripts/run_pipeline.py \
  --script examples/demo_estilo_f/script.json \
  --out-dir ./demo_out \
  --mock-tts
```

### Validaciones automáticas integradas
- **Pre-validación de `script.json`:** exige `scenes` no vacío, `verified_facts` con `source_url` (`https://...`) y `source_label`, `dramatization_notes` y `target_duration_sec <= 180`.
- **Historial anti-repetición (`--history`):** aborta si el título o slug ya existe en `.video-viral/history.json` (usa `--allow-duplicate` si quieres forzarlo) y registra automáticamente `VV-XXX` cuando `qc_check.py` devuelve `LISTO`.
- **Fuentes multiplataforma (`--font`):** busca fuentes bold en Linux, macOS y Windows (`arialbd.ttf`, `segoeuib.ttf`) o acepta `--font /ruta/fuente.ttf`, con salto de línea y auto-reducción automática en `card_title`, `card_subtitle` y `card_bullets`.

---

## Flujo 3: Modo Clips IA Generativa (`9:16` — Veo / Google Flow / Kling / Sora)

Úsalo para **ficción, comedia o historias animadas** donde el Estilo F vectorial flat no aplica:

### Reglas obligatorias de continuidad
1. **Ficha visual fija por personaje:** define una ficha inmutable (`character_bible`: ropa, edad, rasgos, paleta, iluminación y lente) y repítela/adjunta la imagen de referencia en **cada prompt**.
2. **Clips de `6–10 s` con continuidad de fotograma:** para escenas continuas, extrae el **último fotograma** del clip `N` y úsalo como **primer fotograma de referencia** del clip `N+1` para evitar saltos de identidad o escenario.
3. **Contrato JSON de prompts y orden de montaje (`04_clips_plan.json`):**
```json
{
  "mode": "CLIPS_IA",
  "aspect_ratio": "9:16",
  "character_bible": [
    {
      "name": "Protagonista",
      "fixed_visual_prompt": "Descripción inmutable de rostro, ropa, estilo visual y luz",
      "reference_image": "refs/protagonista.png"
    }
  ],
  "clips": [
    {
      "order": 1,
      "duration_sec": 8,
      "generator": "Veo | Google Flow | Kling | Sora",
      "continuity_from_previous_last_frame": false,
      "prompt": "Prompt completo incluyendo ficha visual fija",
      "file": "clips/clip_01.mp4"
    },
    {
      "order": 2,
      "duration_sec": 8,
      "generator": "Veo | Google Flow | Kling | Sora",
      "continuity_from_previous_last_frame": true,
      "prompt": "Continuación exacta desde último fotograma de clip_01 + ficha visual fija",
      "file": "clips/clip_02.mp4"
    }
  ]
}
```

### Ensamblaje local y QC (`scripts/concat_clips.py`)
```bash
python3 scripts/concat_clips.py \
  --plan 04_clips_plan.json \
  --music ./musica_fondo.mp3 \
  --history .video-viral/history.json \
  --out output/final.mp4
```

---

## Reglas Editoriales y Fuentes para Casos Reales

Cuando el video trate hechos reales, historia, ciencia o noticias:
1. **Cada dato importante requiere fuente verificable:** incluir `source_url` (`https://...`) y `source_label` dentro de `verified_facts`. No inventar estadísticas ni citas.
2. **Separar hechos de dramatización:** declarar en `dramatization_notes` cualquier recurso visual simplificado o reconstrucción narrativa.
3. **Cero plagio de referencias:** extraer solo principios abstractos de ritmo y montaje; nunca copiar frases ni la estructura literal escena por escena.

---

## Rúbrica de Potencial Creativo (0–95%)

> **Nota de honestidad:** esta puntuación es una **heurística editorial interna** para filtrar borradores flojos. **Un 85% o más NO predice ni garantiza que un video se hará viral.**

Consulta los tramos calibrados (bajo / medio / alto) para cada uno de los 6 pilares en `references/subagents_prompts.md`:
- Gancho 0–3 s (`25`), Originalidad (`20`), Ritmo y Estructura (`20`), Utilidad/Saves (`20`), Claridad sin audio (`10`), Conversación (`5`).
- **85% – 95%:** `APROBADO` *(tope máximo 95%; nunca inflar)*.
- **< 85% o fallo de fuentes:** `REHACER` *(ver `examples/demo_estilo_f/expected_review_rejected.json`)*.

---

## Roadmap

- **Estilos B, C y D:** hoy cuentan con guías de dirección completas en `references/estilos.md`; se convertirán en pipelines ejecutables con pruebas reproducibles.
- **Estilo G:** la plantilla en `templates/estilo-g-roblox/` requiere `three` y `playwright`; no está cubierta por las pruebas offline.

---

## Privacidad y Límites Conocidos

- **`edge-tts` usa la nube de Microsoft:** al ejecutar `tts_palabras.py` o `render_estilo_a_duo.py` sin `--mock` / `--mock-tts`, el texto del guion se envía a los servidores TTS de Microsoft (si necesitas privacidad estrictamente offline, usa un motor local como `piper` o `--mock-tts`).
- **Render en CPU:** `render_estilo_a_duo.py`, `render_estilo_f.py` y `concat_clips.py` corren en CPU con Pillow/`ffmpeg`.
- **Inspección visual manual:** `qc_check.py` automatiza métricas técnicas y extrae capturas, pero siempre debes revisar `contact_sheet.png`.
- **Sin publicación automática:** la entrega termina en disco sin credenciales ni MCPs de redes sociales.

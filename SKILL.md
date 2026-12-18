---
name: video-viral
description: 'Skill ejecutable (v3) para planear, guionizar, renderizar y validar videos cortos verticales (30s–2:55 min) en Estilo F (Explainer 2D Flat + Captions Karaoke) y Modo Clips IA Generativa (Veo/Kling/Sora ensamblados con ffmpeg). Producción local con servicios opcionales en la nube (edge-tts), rúbrica calibrada de potencial creativo (0–95%), QC automatizado con ffprobe, historial anti-repetición, reglas de fuentes para casos reales y soporte en sesión única o con subagentes opcionales.'
---
# Video Viral (v3) — Flujo Ejecutable de Videos Cortos Verticales

Esta skill guía y ejecuta la producción de videos verticales (`1080×1920 @ 30fps`, de **30 s a 2:55 min**) con **producción local y servicios opcionales en la nube** (el renderizado, ensamblaje, historial y control de calidad corren en tu máquina; `edge-tts` es un servicio opcional en la nube de Microsoft que recibe el texto de la locución).

**Alcance v3 (sólido y probado):**
- **Estilo F — Explainer 2D Flat + Captions Karaoke con caja azul (`#2F6FED`)**: flujo ejecutable de punta a punta (`scripts/run_pipeline.py`, `tts_palabras.py`, `render_estilo_f.py`, `qc_check.py`) con alineación por timestamps reales (`words.json`), validación previa de `script.json`, música opcional con *ducking*, configuración de idioma (`--lang`), historial `.video-viral/history.json` y pruebas automatizadas.
- **Modo Clips IA Generativa (`9:16`)**: flujo para ficción, comedia o historias animadas generadas con **Veo / Google Flow / Kling / Sora** y ensambladas localmente con `scripts/concat_clips.py` (`--plan`, `--history`, ducking opcional) + `scripts/qc_check.py`.
- **Roadmap (aún sin plantilla ejecutable):** Estilo D (2D Noir en Remotion) y estilos 3D Low-Poly / POV Retro / Machinima.

**No incluye** secretos, credenciales ni MCPs de publicación automática en redes sociales.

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
| **4** | **Producción (`video-producer`)** | Solo arranca tras `APROBADO`. Ejecuta `scripts/run_pipeline.py` (Estilo F) o `scripts/concat_clips.py` (Modo Clips IA). | `output/final.mp4` |
| **5** | **Control de calidad (`video-qc-director`)** | Ejecuta `scripts/qc_check.py` (archivos, resolución, fps, códecs, audio, duración y luma inicial) y genera `contact_sheet.png` + 3 frames clave para inspección visual manual. | `05_qc_report.json` (`LISTO` / `CORREGIR`, máx. 3 rondas) |
| **6** | **Paquete de lanzamiento (`launch-analyst`)** | Solo arranca tras `LISTO`. Extrae portada, redacta caption + CTA + hashtags para subida manual y confirma el registro `VV-XXX` en `.video-viral/history.json`. | `06_launch_pack.json` + `history.json` |

---

## Flujo 1: Estilo F Ejecutable (Explainer 2D Flat + Captions Karaoke)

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

## Flujo 2: Modo Clips IA Generativa (`9:16` — Veo / Google Flow / Kling / Sora)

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
Una vez descargados los clips `.mp4`, únelos, normaliza a `1080×1920 @ 30fps` (`h264/yuv420p`, `aac 48 kHz`), mezcla música opcional y normaliza el audio a `-14 LUFS / -1.5 dBTP`:

```bash
python3 scripts/concat_clips.py \
  --clips clips/clip_01.mp4 clips/clip_02.mp4 \
  --music ./musica_fondo.mp3 \
  --out output/final.mp4

python3 scripts/qc_check.py \
  --video output/final.mp4 \
  --qc-dir output/qc \
  --report output/05_qc_report.json
```

---

## Catálogo de Estilos Visuales (A–G)

Elige el estilo antes de guionizar. Detalles completos en [`references/estilos.md`](references/estilos.md):

| Estilo | Modo | Soporte en este repo |
| :-: | :--- | :--- |
| **A** | True-Crime / Historias reales 3D Low-Poly | Guía de dirección |
| **B** | Relatos cotidianos 3D Retro POV 1.ª persona | Guía de dirección |
| **C** | Suspenso 2D Noir por partes (Remotion) | Guía de dirección |
| **F** | Explainer 2D Flat + captions karaoke caja azul | **Ejecutable** (`scripts/run_pipeline.py`) + plantilla Remotion `templates/estilo-f-remotion/` |
| **G** | Machinima Roblox 3D (three.js + Playwright) | Plantilla `templates/estilo-g-roblox/` |
| **Clips IA** | Veo / Flow / Kling / Sora | **Ejecutable** (`scripts/concat_clips.py`) |

Todos los estilos pasan por las mismas 6 etapas, el mismo QC (`scripts/qc_check.py`) y el mismo historial anti-repetición.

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

- **Estilos A, B y C:** hoy son guías de dirección; se convertirán en plantillas ejecutables cuando tengan scripts y pruebas reproducibles.
- **Estilo G:** la plantilla requiere `three`, `playwright` y ajustar rutas en `render.mjs`; no está cubierta por las pruebas.

---

## Privacidad y Límites Conocidos

- **`edge-tts` usa la nube de Microsoft:** al ejecutar `tts_palabras.py` sin `--mock`, el texto del guion se envía a los servidores TTS de Microsoft (si necesitas privacidad estrictamente offline, usa un motor local como `piper` o `--mock`).
- **Render en CPU:** `render_estilo_f.py` y `concat_clips.py` corren en CPU con Pillow/`ffmpeg`.
- **Inspección visual manual:** `qc_check.py` automatiza métricas técnicas y extrae capturas, pero siempre debes revisar `contact_sheet.png`.
- **Sin publicación automática:** la entrega termina en disco sin credenciales ni MCPs de redes sociales.

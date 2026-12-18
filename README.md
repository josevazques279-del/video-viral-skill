# 🎬 Video Viral Skill (v3.2) — Todos los Modos (A–G + Clips IA)

🌐 **Web:** https://josevazques279-del.github.io/video-viral-skill-web/

[![Web](https://img.shields.io/badge/web-GitHub%20Pages-2F6FED)](https://josevazques279-del.github.io/video-viral-skill-web/)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-SKILL.md-blue)](#instalación-como-agent-skill)
[![Tests](https://img.shields.io/badge/tests-unittest-brightgreen)](#pruebas-y-verificación)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**`video-viral`** es una **Agent Skill** abierta y ejecutable (compatible con **Antigravity**, **Claude Code**, **Codex CLI**, **Cursor** y **Gemini CLI**) para planear, guionizar, renderizar, ensamblar y validar videos verticales (`1080×1920 @ 30fps`, de **30 s a 2:55 min**) en **7 estilos visuales (A–G) + Modo Clips IA**.

> **Transparencia y privacidad:** la producción (renderizado, ensamblaje, historial y control de calidad) corre localmente en tu máquina, pero **el paso de voz con `edge-tts` es un servicio opcional en la nube de Microsoft** que recibe el texto del guion. Para pruebas sin red, los scripts incluyen `--mock` / `--mock-tts`. Este repositorio **no** incluye secretos ni MCPs de publicación automática en redes sociales.

---

## ✨ Novedades y capacidades en v3.2

1. **Estilo A — Dúo Animado con Imágenes IA + Lip-Sync (`scripts/prep_puppets.py` + `scripts/render_estilo_a_duo.py`):**
   - Pipeline ejecutable de punta a punta para diálogos **TÚ + IA** con sprites 3D estilo Pixar/Clay (incluye sprites listos en `templates/estilo-a-duo/sprites/` y `prep_puppets.py` para recortar tus propias imágenes IA en fondo verde `#00FF00` y borrar la boca estática).
   - 2 voces distintas (`edge-tts` con `WordBoundary` o `--mock-tts`), lip-sync por **Rhubarb Lip Sync** (si está instalado) o envolvente RMS, rebote del robot IA, tarjeta HUD superior, subtítulos karaoke coloreados por hablante, música lo-fi y `qc_check.py`.
   - Exporta `duo_timeline.json` y `duo_motion.json` compatibles con la plantilla Remotion `templates/estilo-a-duo/DuoPuppet.tsx`.
2. **Estilo F — Explainer 2D Flat + Captions Karaoke con caja azul `#2F6FED` (`scripts/run_pipeline.py`):**
   - Pre-validación estricta de `script.json`, alineación real por `words.json`, música opcional con *ducking*, fuentes multiplataforma y plantilla Remotion (`templates/estilo-f-remotion/EstiloF.tsx`).
3. **Modo Clips IA Generativa (`scripts/concat_clips.py`):**
   - Guía para **Veo / Google Flow / Kling / Sora** (ficha visual fija + continuidad de fotograma), validación de `--plan`, `--history` y ducking.
4. **Catálogo completo A–G en [`references/estilos.md`](references/estilos.md):**
   - Incluye también guías completas de dirección para **Estilo B (True-Crime 3D Low-Poly)**, **Estilo C (Relatos POV 3D Retro)**, **Estilo D (Suspenso 2D Noir Remotion)**, **Estilo E (Motion & Art Suite)** y plantilla Three.js + Playwright para **Estilo G (Machinima Roblox 3D)**.
5. **Control de calidad automatizado (`scripts/qc_check.py`):** valida resolución, fps, códecs, duración, luma inicial, sonoridad (`LUFS`), True Peak (`<= -1.0 dBTP`) y silencios largos anormales + `contact_sheet.png`.

---

## 🎨 Estilos disponibles (A–G + Clips IA)

Catálogo completo en [`references/estilos.md`](references/estilos.md):

| Estilo | Modo | Soporte |
| :-: | :-- | :-- |
| **A** | Dúo Animado con Imágenes IA + Lip-Sync (`@daybi_ai` / Puppets) | **Ejecutable** (`scripts/render_estilo_a_duo.py` + `prep_puppets.py`) + sprites y plantilla Remotion (`templates/estilo-a-duo/`) |
| **B** | True-Crime / Historias Reales 3D Low-Poly (`@moderniza.historias`) | Guía de dirección completa |
| **C** | Relatos Cotidianos 3D Retro POV 1.ª Persona (`@chistorias.alch`) | Guía de dirección completa |
| **D** | Suspenso 2D Noir por Partes (`@darklabs1`, Remotion) | Guía de dirección completa |
| **E** | Motion & Art Suite (Formato Libre) | Guía de orquestación Zero-Bloat |
| **F** | Explainer 2D Flat + captions karaoke caja azul (`@el_archivo_sagrado`) | **Ejecutable** (`scripts/run_pipeline.py`) + plantilla Remotion (`templates/estilo-f-remotion/`) |
| **G** | Machinima Roblox 3D (`@custerkbloxy`) | Plantilla Three.js + Playwright (`templates/estilo-g-roblox/`) |
| **Clips IA** | Veo / Google Flow / Kling / Sora (`9:16`) | **Ejecutable** (`scripts/concat_clips.py`) |

---

## ⚡ Pruébalo en 1 minuto

```bash
git clone https://github.com/josevazques279-del/video-viral-skill.git
cd video-viral-skill
pip install -r requirements.txt

# 1. Demo Estilo A — Dúo con imágenes IA + lip-sync (offline con --mock-tts)
python3 scripts/render_estilo_a_duo.py \
  --dialogue examples/demo_estilo_a_duo/dialogue.json \
  --out-dir ./duo_demo \
  --history ./duo_demo/history.json \
  --mock-tts --width 540 --height 960 --fps 24

# 2. Demo Estilo A en Full HD con 2 voces reales (Microsoft edge-tts)
python3 scripts/render_estilo_a_duo.py \
  --dialogue examples/demo_estilo_a_duo/dialogue.json \
  --out-dir ./duo_hd

# 3. Demo Estilo F sin internet (Explainer 2D + caja azul karaoke)
python3 scripts/run_pipeline.py \
  --script examples/demo_estilo_f/script.json \
  --out-dir ./demo_out \
  --history ./demo_out/history.json \
  --mock-tts --width 540 --height 960 --fps 24

# 4. Ensamblar clips generados por IA (Veo / Kling / Sora)
python3 scripts/concat_clips.py \
  --plan 04_clips_plan.json \
  --history .video-viral/history.json \
  --out ./clips_out/final.mp4
```

---

## 📦 Instalación como Agent Skill

```bash
npx skills add josevazques279-del/video-viral-skill
```

O clona el repositorio manualmente en `~/.gemini/skills/video-viral/`, `~/.claude/skills/video-viral/` o `.agents/skills/video-viral/`.

---

## 🧪 Pruebas y Verificación

```bash
python3 -m unittest discover -s tests -v
```

Todas las pruebas corren **100% offline** (sin depender de internet) y validan:
- `prep_puppets.py`: chroma-key verde `#00FF00` con recorte y borrado de boca para lip-sync.
- `render_estilo_a_duo.py`: diálogo de 2 personajes con sprites IA reales, lip-sync, render MP4, `qc_check.py` == `LISTO` y registro en `history.json`.
- `run_pipeline.py` (Estilo F): pre-validación, alineación por timestamps reales, textos largos, duplicados y QC.
- `tts_palabras.py`: `RuntimeError` con 0 palabras, `--rate` negativo y MP3 real en `--mock`.
- `concat_clips.py`: validación de `--plan`, `--ducking`, `--history` y QC.
- `qc_check.py`: detección de silencios largos, sonoridad LUFS y JSON estricto sin `Infinity`.

---

## 🛠️ Dependencias y Límites Conocidos

- **Dependencias:** Python 3.10+, `ffmpeg`/`ffprobe`, y `pip install -r requirements.txt` (`pillow`, `numpy`, `edge-tts`). Opcional: `rhubarb` en `PATH` para lip-sync fonético avanzado en Estilo A.
- **Privacidad de voz:** `edge-tts` envía el texto del guion a servidores de Microsoft; usa un TTS local (como `piper`) o `--mock` / `--mock-tts` si necesitas operar 100% offline.
- **Inspección visual manual:** `qc_check.py` automatiza validaciones técnicas y de audio y genera `contact_sheet.png`, que siempre debe revisarse visualmente.
- **Sin publicación automática:** la entrega siempre es local, sin credenciales ni MCPs de redes sociales.

---

## 📁 Estructura del Repositorio

```text
video-viral-skill/
├── SKILL.md                                    # Instrucciones v3.2 (7 estilos A–G + Modo Clips IA)
├── README.md                                   # Documentación, uso, dependencias y límites
├── requirements.txt                            # Dependencias Python fijadas con versiones mínimas
├── LICENSE                                     # Licencia MIT
├── scripts/
│   ├── _common.py                              # Helpers compartidos (idioma, historial y errores ffmpeg)
│   ├── prep_puppets.py                         # Chroma-key verde (#00FF00) y borrado de boca para sprites IA
│   ├── render_estilo_a_duo.py                  # Pipeline ejecutable Estilo A Dúo (imágenes IA + lip-sync + QC)
│   ├── run_pipeline.py                         # Orquestador Estilo F (validación, música ducking, history, QC)
│   ├── tts_palabras.py                         # Voz + WordBoundary con verificación estricta o --mock offline
│   ├── render_estilo_f.py                      # Renderizador 2D Flat + timestamps reales + wrap/auto-fit + --font
│   ├── concat_clips.py                         # Ensamblador 9:16 (--plan, --history, ducking, -14 LUFS)
│   └── qc_check.py                             # Validación ffprobe + LUFS/TP/silencios + evidencia visual
├── templates/
│   ├── estilo-a-duo/                           # Plantilla Remotion DuoPuppet.tsx + sprites IA 3D listos
│   ├── estilo-f-remotion/                      # Plantilla Remotion EstiloF.tsx
│   └── estilo-g-roblox/                        # Plantilla Three.js + Playwright (scene.html + render.mjs)
├── examples/
│   ├── history_template.json                   # Esquema inicial de .video-viral/history.json
│   ├── demo_estilo_a_duo/
│   │   └── dialogue.json                       # Diálogo de muestra TÚ + IA listo para renderizar
│   └── demo_estilo_f/
│       ├── script.json                         # Guion de muestra con fuentes verificables
│       ├── expected_review.json                # Ejemplo APROBADO
│       ├── expected_review_rejected.json       # Ejemplo REHACER
│       └── words_sample.json                   # Ejemplo de timestamps palabra por palabra
├── references/
│   ├── estilos.md                              # Catálogo completo de los 7 estilos (A–G) + Clips IA
│   └── subagents_prompts.md                    # Contratos JSON + rúbrica calibrada por tramos
└── tests/
    └── test_pipeline.py                        # Suite de pruebas automatizadas 100% offline (unittest)
```

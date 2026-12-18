# 🎬 Video Viral Skill (v3) — Flujo Ejecutable de Videos Cortos Verticales

🌐 **Web:** https://josevazques279-del.github.io/video-viral-skill-web/

[![Web](https://img.shields.io/badge/web-GitHub%20Pages-2F6FED)](https://josevazques279-del.github.io/video-viral-skill-web/)

[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-SKILL.md-blue)](#instalación)
[![Tests](https://img.shields.io/badge/tests-unittest-brightgreen)](#pruebas-y-verificación)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**`video-viral`** es una **Agent Skill** abierta y ejecutable (compatible con **Antigravity**, **Claude Code**, **Codex CLI**, **Cursor** y **Gemini CLI**) para planear, guionizar, renderizar, ensamblar y validar videos verticales (`1080×1920 @ 30fps`, de **30 s a 2:55 min**).

> **Transparencia y privacidad:** la producción (renderizado, ensamblaje, historial y control de calidad) corre localmente en tu máquina, pero **el paso de voz con `edge-tts` es un servicio opcional en la nube de Microsoft** que recibe el texto del guion. Para pruebas sin red, los scripts incluyen `--mock` / `--mock-tts`. Este repositorio **no** incluye secretos ni MCPs de publicación automática en redes sociales.

---

## ✨ Novedades y capacidades en v3

1. **Flujo ejecutable Estilo F (Explainer 2D Flat + Captions Karaoke con caja azul `#2F6FED`):**
   - Pre-validación estricta de `script.json` (fuentes `https://`, `dramatization_notes`, `target_duration_sec <= 180`).
   - Alineación de escenas usando los timestamps reales de `words.json` (con fallback proporcional solo si está vacío o incompleto).
   - Voz con verificación estricta de audio y `WordBoundary` (`scripts/tts_palabras.py`, con MP3 real en `--mock`).
   - Música de fondo opcional con *ducking* automático, *fade-out* y normalización `-14 LUFS / -1.5 dBTP` (`--music`).
   - Fuentes multiplataforma (Linux, macOS, Windows + `--font`), auto-ajuste de textos largos e idioma configurable (`--lang es|en`).
   - Historial anti-repetición integrado (`.video-viral/history.json`, `--history`, `--allow-duplicate`).
2. **Nuevo Modo Clips IA Generativa (`scripts/concat_clips.py`):**
   - Guía en `SKILL.md` para **Veo / Google Flow / Kling / Sora** (ficha visual fija por personaje y continuidad de último fotograma → primer fotograma en clips de `6–10 s`).
   - Validación opcional de plan (`--plan 04_clips_plan.json`), paridad con `--history`/`--allow-duplicate`, ducking opcional (`sidechaincompress`) o volumen fijo (`--fixed-music-volume`), listo para `scripts/qc_check.py`.
3. **Dos modos de ejecución equivalentes:**
   - **Modo 1 — Sesión única secuencial (por defecto):** funciona en cualquier agente sin subagentes.
   - **Modo 2 — Multi-agente (opcional):** usa los mismos contratos JSON (`references/subagents_prompts.md`) con **rúbrica calibrada por tramos** (bajo / medio / alto) para `script-judge`.
4. **Control de calidad automatizado (`scripts/qc_check.py`):** valida con `ffprobe`/`ffmpeg` resolución, fps, códecs, duración, luma inicial, sonoridad integrada (`LUFS`), True Peak (`<= -1.0 dBTP`) y silencios largos anormales, además de guardar evidencia visual (`contact_sheet.png` + 3 frames + `05_qc_report.json`).

---

## ⚡ Pruébalo en 1 minuto

```bash
git clone https://github.com/josevazques279-del/video-viral-skill.git
cd video-viral-skill
pip install -r requirements.txt

# 1. Demo Estilo F sin internet (audio sintético local)
python3 scripts/run_pipeline.py \
  --script examples/demo_estilo_f/script.json \
  --out-dir ./demo_out \
  --history ./demo_out/history.json \
  --mock-tts \
  --width 540 --height 960 --fps 24

# 2. Demo Estilo F en Full HD con voz real (usa Microsoft edge-tts en la nube) y música opcional
python3 scripts/run_pipeline.py \
  --script examples/demo_estilo_f/script.json \
  --out-dir ./demo_hd \
  --music ./musica.mp3

# 3. Ensamblar clips generados por IA (Veo / Kling / Sora) desde un plan JSON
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
- JSON de ejemplo (aprobado, rechazado, plantilla de historial y timestamps).
- Validación previa de `script.json` (URL inválida y duración `> 180 s`).
- Alineación real de escenas por timestamps de `words.json` con pausas desiguales y error legible si `scenes` está vacío.
- Detección de duplicados y registro automático en `history.json` tras QC `LISTO` (tanto en `run_pipeline.py` como en `concat_clips.py`).
- Render Estilo F con textos largos en español + `qc_check.py`.
- Análisis programático de audio en `qc_check.py` (LUFS, True Peak y silencios largos anormales).
- `tts_palabras.py`: `RuntimeError` con 0 palabras en `edge-tts` (mockeado) y MP3 real en `synthesize_mock()`.
- `concat_clips.py`: validación de `--plan`, ducking y validación con `qc_check.py`.

---

## 🎨 Estilos disponibles (A–G)

Catálogo completo en [`references/estilos.md`](references/estilos.md):

| Estilo | Soporte |
| :-- | :-- |
| A — True-Crime 3D Low-Poly | Guía de dirección |
| B — Relatos 3D Retro POV | Guía de dirección |
| C — Suspenso 2D Noir (Remotion) | Guía de dirección |
| F — Explainer 2D + captions karaoke | **Ejecutable** + plantilla Remotion (`templates/estilo-f-remotion/`) |
| G — Machinima Roblox 3D | Plantilla three.js (`templates/estilo-g-roblox/`) |
| Clips IA (Veo/Kling/Sora) | **Ejecutable** (`scripts/concat_clips.py`) |

## 🗺️ Roadmap

- Convertir los estilos A, B y C en plantillas ejecutables con pruebas reproducibles.

---

## 🛠️ Dependencias y Límites Conocidos

- **Dependencias:** Python 3.10+, `ffmpeg`/`ffprobe`, y `pip install -r requirements.txt` (`pillow`, `numpy`, `edge-tts`).
- **Privacidad de voz:** `edge-tts` envía el texto del guion a servidores de Microsoft; usa un TTS local (como `piper`) o `--mock` si necesitas operar 100% offline.
- **Rúbrica editorial:** la *Rúbrica de potencial creativo (0–95%)* es una heurística interna; un puntaje `>= 85%` no predice ni garantiza viralidad.
- **Inspección visual manual:** `qc_check.py` automatiza validaciones técnicas y de audio y genera capturas, pero un humano o agente multimodal debe revisar `contact_sheet.png`.
- **Sin publicación automática:** la entrega siempre es local, sin credenciales ni MCPs de redes sociales.

---

## 📁 Estructura del Repositorio

```text
video-viral-skill/
├── SKILL.md                                    # Instrucciones v3 (Estilo F + Modo Clips IA)
├── README.md                                   # Documentación, uso, dependencias y límites
├── requirements.txt                            # Dependencias Python fijadas con versiones mínimas
├── LICENSE                                     # Licencia MIT
├── scripts/
│   ├── _common.py                              # Helpers compartidos (idioma, historial y errores ffmpeg)
│   ├── run_pipeline.py                         # Orquestador Estilo F (validación, música ducking, history, QC)
│   ├── tts_palabras.py                         # Voz + WordBoundary con verificación estricta o --mock offline
│   ├── render_estilo_f.py                      # Renderizador 2D Flat + timestamps reales + wrap/auto-fit + --font
│   ├── concat_clips.py                         # Ensamblador 9:16 (--plan, --history, ducking, -14 LUFS)
│   └── qc_check.py                             # Validación ffprobe + LUFS/TP/silencios + evidencia visual
├── examples/
│   ├── history_template.json                   # Esquema inicial de .video-viral/history.json
│   └── demo_estilo_f/
│       ├── script.json                         # Guion de muestra con fuentes verificables
│       ├── expected_review.json                # Ejemplo APROBADO
│       ├── expected_review_rejected.json       # Ejemplo REHACER
│       └── words_sample.json                   # Ejemplo de timestamps palabra por palabra
├── references/
│   └── subagents_prompts.md                    # Contratos JSON + rúbrica calibrada por tramos
└── tests/
    └── test_pipeline.py                        # Suite de pruebas automatizadas 100% offline (unittest)
```

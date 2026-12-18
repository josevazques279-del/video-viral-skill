# 🎬 Video Viral Skill — Flujo Ejecutable de Videos Cortos Verticales

[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-SKILL.md-blue)](#instalación)
[![Tests](https://img.shields.io/badge/tests-unittest-brightgreen)](#pruebas-y-verificación)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**`video-viral`** es una **Agent Skill** abierta y ejecutable (compatible con **Antigravity**, **Claude Code**, **Codex CLI**, **Cursor** y **Gemini CLI**) para planear, guionizar, renderizar y validar videos verticales (`1080×1920 @ 30fps`, de **30 s a 2:55 min**).

> **Transparencia y privacidad:** la producción (renderizado, mezcla y control de calidad) corre localmente en tu máquina, pero **el paso de voz con `edge-tts` es un servicio opcional en la nube de Microsoft** que recibe el texto del guion. Para pruebas 100% sin red, todos los scripts incluyen modo `--mock` / `--mock-tts`. Este repositorio **no** incluye secretos ni MCPs de publicación automática en redes sociales.

---

## ✨ Qué incluye esta versión (v1 enfocada y ejecutable)

1. **Flujo real de punta a punta para Estilo F (Explainer 2D Flat + Captions Karaoke con caja azul `#2F6FED`):**
   `script.json` → voz y marcas de tiempo (`tts_palabras.py`) → normalización `-14 LUFS` → render `1080×1920 @ 30fps` (`render_estilo_f.py`) → validación automatizada + evidencia visual (`qc_check.py`).
2. **Dos modos de ejecución reales:**
   - **Sesión única secuencial (por defecto):** funciona en cualquier agente que no soporte subagentes, ejecutando las 6 etapas en orden sin fingir delegación.
   - **Multi-agente (opcional):** si tu agente soporta subagentes, puede delegar cada etapa usando los mismos contratos JSON (`references/subagents_prompts.md`).
3. **Rúbrica de potencial creativo (0–95%):** heurística editorial interna para filtrar borradores flojos antes de renderizar *(no predice ni garantiza viralidad)*.
4. **Reglas de fuentes para casos reales:** exige `source_url` verificable por cada hecho importante, separa `verified_facts` de `dramatization_notes` y prohíbe copiar frases o estructuras literales de videos de referencia.
5. **Control de calidad automatizado:** `scripts/qc_check.py` valida con `ffprobe`/`ffmpeg` resolución, fps, códecs, audio, duración, archivos esperados y fotograma inicial, y genera `contact_sheet.png` + 3 frames clave para inspección visual manual.
6. **Ejemplo ejecutable y pruebas automatizadas:** `examples/demo_estilo_f/` + `tests/test_pipeline.py`.

---

## ⚡ Pruébalo en 1 minuto (Demo completa)

```bash
git clone https://github.com/josevazques279-del/video-viral-skill.git
cd video-viral-skill
pip install pillow numpy edge-tts

# 1. Ejecutar el demo completo SIN internet (audio sintético local, ~5 segundos)
python3 scripts/run_pipeline.py \
  --script examples/demo_estilo_f/script.json \
  --out-dir ./demo_out \
  --mock-tts \
  --width 540 --height 960 --fps 24

# 2. O ejecutar en Full HD vertical con voz real (usa Microsoft edge-tts en la nube)
python3 scripts/run_pipeline.py \
  --script examples/demo_estilo_f/script.json \
  --out-dir ./demo_hd
```

Esto produce:
- `demo_out/final.mp4` — video vertical H.264/AAC listo para revisar
- `demo_out/words.json` — timestamps palabra por palabra
- `demo_out/05_qc_report.json` — resultado automatizado de `ffprobe` + checklist manual
- `demo_out/qc/contact_sheet.png` y `frame_01_start.png` / `frame_02_mid.png` / `frame_03_end.png`

---

## 📦 Instalación como Agent Skill

### Con `npx skills`
```bash
npx skills add josevazques279-del/video-viral-skill
```

### Manual
Copia el repositorio a la carpeta de skills de tu agente (`~/.gemini/skills/video-viral/`, `~/.claude/skills/video-viral/` o `.agents/skills/video-viral/`).

---

## 🛠️ Dependencias

| Dependencia | Requerida para | Notas |
| :--- | :--- | :--- |
| **Python 3.10+** | Todos los scripts y pruebas | Probado en Python 3.12 |
| **`ffmpeg` y `ffprobe`** | Renderizado, normalización `-14 LUFS` y QC | Instalar vía `apt`, `brew` o descarga oficial |
| **`pillow` y `numpy`** | `render_estilo_f.py` y `qc_check.py` | `pip install pillow numpy` |
| **`edge-tts`** *(opcional)* | Voz neural con `WordBoundary` | **Servicio en la nube de Microsoft.** No necesario con `--mock` / `--mock-tts`. |

---

## 🧪 Pruebas y Verificación

La suite de pruebas valida los JSON de ejemplo, el script de TTS en modo offline y ejecuta un render completo de demostración con verificación `qc_check.py` (sin necesitar acceso a internet):

```bash
python3 -m unittest discover -s tests -v
```

---

## 🎨 Alcance Actual y Roadmap de Estilos

- **Incluido y ejecutable (v1):**
  - **Estilo F — Explainer 2D Flat + Captions Karaoke (`#2F6FED`)**: pipeline completo ejecutable con `scripts/run_pipeline.py`, ejemplo y tests.
- **Documentado como plantilla adicional:**
  - **Estilo D — Suspenso 2D Noir por Partes (Remotion)**: guía editorial compatible con los mismos contratos JSON y `qc_check.py`.
- **Roadmap (se añadirán cuando tengan ejemplos ejecutables y probados):**
  - True-Crime 3D Low-Poly (Blender / Three.js)
  - Relatos POV Retro 1.ª Persona
  - Dúo 3D en Escritorio y Machinima 3D

---

## ⚠️ Límites Conocidos

1. **Privacidad de voz:** `edge-tts` envía el texto de la locución a los servidores de Microsoft. Si trabajas con guiones confidenciales, usa un TTS local (como `piper`) o `--mock` para pruebas.
2. **La rúbrica editorial no predice viralidad:** un puntaje `>= 85%` en la *Rúbrica de potencial creativo* solo indica que el guion cumple buenas prácticas de claridad, ritmo y fuentes verificadas; el rendimiento real depende de audiencia, distribución y tema.
3. **Inspección visual manual necesaria:** `qc_check.py` automatiza validaciones técnicas y extrae capturas, pero un humano o agente multimodal debe abrir `contact_sheet.png` para confirmar composición, legibilidad y ausencia de erratas.
4. **Render en CPU:** el renderizador incluido prioriza portabilidad y cero dependencias de GPU; clips largos en `1080×1920 @ 30fps` tardan más en CPUs modestos.
5. **Sin publicación automática:** el flujo termina generando el video y el paquete de texto local; la subida a plataformas siempre es manual.

---

## 📁 Estructura del Repositorio

```text
video-viral-skill/
├── SKILL.md                              # Instrucciones principales de la Agent Skill
├── README.md                             # Documentación, dependencias y límites conocidos
├── LICENSE                               # Licencia MIT
├── scripts/
│   ├── run_pipeline.py                   # Orquestador ejecutable de punta a punta (Estilo F)
│   ├── tts_palabras.py                   # Voz + timestamps por palabra (edge-tts nube o --mock offline)
│   ├── render_estilo_f.py                # Renderizador 2D Flat + Captions Karaoke (Pillow + ffmpeg)
│   └── qc_check.py                       # Validación automatizada (ffprobe) + evidencia visual
├── examples/
│   └── demo_estilo_f/
│       ├── script.json                   # Guion de muestra con fuentes verificables y dramatización separada
│       ├── expected_review.json          # Ejemplo de salida de la Rúbrica de potencial creativo
│       └── words_sample.json             # Ejemplo de timestamps palabra por palabra
├── references/
│   └── subagents_prompts.md              # Contratos JSON para sesión única o subagentes opcionales
└── tests/
    └── test_pipeline.py                  # Pruebas automatizadas (JSON, TTS offline y render E2E + QC)
```

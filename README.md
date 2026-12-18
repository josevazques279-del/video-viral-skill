# 🎬 Video Viral Skill — Fábrica Multi-Agente de Videos Cortos para IA

[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-SKILL.md-blue)](#instalación)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**`video-viral`** es una **Agent Skill** abierta (compatible con **Antigravity**, **Claude Code**, **Codex CLI**, **Cursor** y **Gemini CLI**) que convierte a tu agente de IA en una **fábrica de producción de videos verticales de alta retención** (`1080×1920 @ 30fps`, de **30 s a 2:55 min**) listos para TikTok, Instagram Reels y YouTube Shorts.

> **100% local y sin credenciales externas:** esta versión pública no incluye secretos, cuentas personales ni MCPs de publicación automática en redes sociales. Produce el video final, lo valida visualmente y genera el paquete de lanzamiento (portada, caption, CTA y hashtags) listo para que tú decidas dónde y cuándo subirlo.

---

## ✨ ¿Qué hace esta skill?

1. **Orquesta una Fábrica de 6 Subagentes con Gates de Calidad:** ningún guion pasa a producción si saca menos de **85% en el Viral Score**, y ningún video se entrega sin pasar validación técnica (`ffprobe`) e inspección visual de frames.
2. **Ofrece 7 Estilos Visuales (Opciones A–G):** desde 3D low-poly flat-shaded y POV en 1.ª persona hasta 2D Noir en Remotion, Explainer 2D con captions karaoke y caja azul de editor, y Machinima 3D estilo Roblox.
3. **Aplica Memoria Anti-Repetición:** registra cada video producido en `.video-viral/history.json` para no repetir temas, ganchos ni estructuras quemadas.
4. **Sincroniza Voz y Subtítulos Palabra por Palabra:** incluye `scripts/tts_palabras.py` basado en `edge-tts` (`WordBoundary`) para exportar audio `.mp3` + marcas de tiempo `.json` por palabra.
5. **Evalúa con Honestidad Brutal (Viral Score 0–95%):** califica cada idea sobre 6 pilares ponderados (Gancho 0–3 s, Originalidad, Retención, Saves/Shares, Claridad sin audio y Comentarios orgánicos) y rechaza contenido genérico (*Anti-Slop*).

---

## 🏭 Arquitectura: Fábrica de 6 Subagentes

```mermaid
flowchart LR
    A["1. outlier-hunter<br/>Investiga outliers >= 5x"] --> B["2. scriptwriter<br/>Guion escena a escena"]
    B --> C{"3. script-judge<br/>Viral Score >= 85%?"}
    C -- "REHACER (máx. 3 rondas)" --> B
    C -- "APROBADO" --> D["4. video-producer<br/>Voz, audio -14 LUFS y render"]
    D --> E{"5. video-qc-director<br/>ffprobe + revisión visual"}
    E -- "CORREGIR (máx. 3 rondas)" --> D
    E -- "LISTO" --> F["6. launch-analyst<br/>Portada, caption, hashtags e historial"]
```

| # | Subagente | Responsabilidad | Artefacto de salida |
| :-: | :--- | :--- | :--- |
| **1** | `outlier-hunter` | Analiza videos outliers (`>= 5×` sobre la mediana de su creador) en 5 capas y propone un tema original. | `01_outlier_blueprint.json` |
| **2** | `scriptwriter` | Escribe el guion escena por escena con 2 ganchos A/B, tiempos, visuales, palabras clave y SFX. | `02_script_vN.json` |
| **3** | `script-judge` | Juez solo-lectura que califica con el Viral Score (0–95%). Rechaza si saca `< 85%` o tiene clichés. | `03_script_review_vN.json` |
| **4** | `video-producer` | Genera voz (`tts_palabras.py`), mezcla audio `-14 LUFS`, renderiza `1080×1920 @ 30fps` y saca frames QA. | `04_render_manifest.json` + `.mp4` |
| **5** | `video-qc-director` | Valida `ffprobe` e inspecciona contact sheet + frames full-res (captions, clipping 3D, cortes). | `05_qc_report_vM.json` |
| **6** | `launch-analyst` | Sugiere mejor frame de portada, redacta caption + CTA + hashtags y actualiza `history.json`. | `06_launch_pack.json` |

---

## 🎨 Los 7 Estilos Visuales Incluidos

| Opción | Estilo | Formato / Motor | Ideal para |
| :-: | :--- | :--- | :--- |
| **A** | **Dúo 3D en el Escritorio** | 3D Low-Poly (`30 fps`) | Diálogos dinámicos entre dos personajes con pantallas HUD |
| **B** | **True-Crime / Historias Reales 3D Low-Poly** | Blender / Three.js + Remotion | Casos reales (hackers, estafas, robos) con badges y arcos de datos 3D |
| **C** | **POV Retro 1.ª Persona** | 3D Low-Poly Retro | Leyendas urbanas y micro-dramas cotidianos con subtítulos por color |
| **D** | **Suspenso 2D Noir por Partes** | Remotion (`1080×1920`) | Thrillers narrados en 2.ª persona (`tú`) con estética negro/rojo/papel |
| **E** | **Motion & Art Suite** | Remotion / Manim / Pixi.js / Three.js | Tipografía cinética, pinturas animadas, dibujo trazo a trazo, ciencia |
| **F** | **Explainer 2D Flat Karaoke** | SVG + React en Remotion | Datos históricos/curiosos con captions karaoke y caja azul de editor (`#2F6FED`) |
| **G** | **Machinima 3D estilo Roblox** | Three.js + Playwright + `ffmpeg` | Historias cómico-melancólicas con avatares R6 y giro meta al final |

---

## 📦 Instalación

### Opción 1: Con `npx skills` (Recomendado)
Compatible con Antigravity, Claude Code, Codex, Cursor y Gemini CLI:

```bash
npx skills add josevazques279-del/video-viral-skill
```

### Opción 2: Instalación manual (clonando el repositorio)

```bash
git clone https://github.com/josevazques279-del/video-viral-skill.git
```

Copia la carpeta a la ruta de skills de tu agente:
- **Antigravity / Gemini:** `~/.gemini/skills/video-viral/`
- **Claude Code:** `~/.claude/skills/video-viral/`
- **Proyecto local:** `.agents/skills/video-viral/`

### Dependencias opcionales (para producción y render local)

```bash
# Voz IA con timestamps por palabra (sin API key)
pip install edge-tts

# Video y audio (Ubuntu/Debian/macOS)
# Asegúrate de tener instalado ffmpeg y Node.js 20+ (para Remotion / Playwright)
ffmpeg -version
node -v
```

---

## 🚀 Cómo usarlo

Una vez instalada la skill, invócala desde tu agente con `/video-viral` o pidiendo directamente lo que necesitas:

### 1. Elegir estilo interactivamente
> `/video-viral`
>
> El agente te mostrará las **7 opciones visuales (A–G)** para que elijas el formato antes de empezar.

### 2. Ejecutar la fábrica completa de 6 subagentes
> `/video-viral Haz un video completo estilo B (True-Crime 3D Low-Poly) de 60 segundos sobre el caso real del gusano Morris de 1988. Usa la fábrica completa de subagentes.`

### 3. Crear un Explainer 2D Karaoke con voz sincronizada (Estilo F)
> `/video-viral Crea un guion y composición en Remotion estilo F sobre cómo se construyó el Faro de Alejandría, de 90 segundos, con voz en español neutro.`

### 4. Evaluar un guion propio con el Viral Score
> `/video-viral Evalúa este guion con script-judge y dime exactamente qué cambiar para pasar de 85%: [pega tu guion]`

### 5. Usar el script de voz + timestamps por separado

```bash
python3 scripts/tts_palabras.py guion.txt voz.mp3 palabras.json es-MX-JorgeNeural +5%
```

Esto genera:
- `voz.mp3`: locución lista para mezclar.
- `palabras.json`: arreglo JSON con `word`, `start` y `end` (en segundos) para sincronizar subtítulos karaoke y cortes de escena.

---

## 📁 Estructura del Repositorio

```text
video-viral-skill/
├── SKILL.md                          # Instrucciones principales de la skill (estándar Agent Skills)
├── README.md                         # Documentación y guía de uso
├── LICENSE                           # Licencia MIT
├── references/
│   └── subagents_prompts.md          # Contratos JSON y roles de los 6 subagentes
└── scripts/
    └── tts_palabras.py               # Generador de voz + timestamps por palabra con edge-tts
```

---

## 📊 Motor de Viral Score (0–95%)

| Pilar | Peso | Qué evalúa |
| :--- | :---: | :--- |
| **1. Gancho 0–3 s (Scroll-Stop)** | 25% | Contraste visual + curiosidad o identificación en `< 1.5 s` |
| **2. Originalidad / Baja Saturación** | 20% | Idea, caso real o giro fresco no quemado |
| **3. Retención y Watch Time (>100%)** | 20% | Open-loop, cambios visuales cada 1.5–3 s, giro y bucle |
| **4. Impulso de Saves y Shares** | 20% | Guardable o compartible |
| **5. Claridad Instantánea (Sin Audio)** | 10% | Comprensible en 3 s solo con imagen + subtítulos |
| **6. Comentarios Orgánicos** | 5% | Pregunta natural o debate en comentarios |

- **85% – 95% 🔥 Ganadora** *(aprobada para producción)*
- **75% – 84% ⚡ Prometedora** *(requiere pulir gancho o ritmo)*
- **55% – 74% 🟡 Riesgo** *(rehacer enfoque)*
- **< 55% 🔴 Descartada**

---

## 📄 Licencia

Distribuido bajo licencia **MIT**. Consulta [LICENSE](LICENSE) para más detalles.

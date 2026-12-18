---
name: video-viral
description: 'Skill ejecutable para planear, guionizar, renderizar y validar videos cortos verticales (30s–2:55 min) en Estilo F (Explainer 2D Flat + Captions Karaoke con caja azul). Producción local con servicios opcionales en la nube (edge-tts), rúbrica de potencial creativo (0–95%), QC automatizado con ffprobe, reglas de fuentes para casos reales y soporte tanto en sesión única secuencial como con subagentes opcionales.'
---
# Video Viral — Flujo Ejecutable de Videos Cortos Verticales

Esta skill guía y ejecuta la producción de videos verticales (`1080×1920 @ 30fps`, de **30 s a 2:55 min**) con **producción local y servicios opcionales en la nube** (el renderizado y el control de calidad corren en tu máquina; `edge-tts` es un servicio opcional en la nube de Microsoft que recibe el texto de la locución).

**Alcance v1 (sólido y probado):**
- **Estilo F — Explainer 2D Flat + Captions Karaoke con caja azul (`#2F6FED`)**: flujo **100% ejecutable de punta a punta** (`scripts/run_pipeline.py`, `tts_palabras.py`, `render_estilo_f.py`, `qc_check.py`) con ejemplo y tests automatizados.
- **Estilo D — 2D Noir por Partes (Remotion)**: plantilla editorial documentada para usuarios que quieran renderizar en Remotion/React.
- *(Otros estilos experimentales como 3D Low-Poly, POV Retro o Machinima 3D están en el Roadmap y no se asumen listos hasta contar con scripts y ejemplos probados.)*

**No incluye** secretos, credenciales ni MCPs de publicación automática en redes sociales. El resultado siempre se entrega en disco junto con su reporte de control de calidad y paquete de texto para publicación manual.

---

## Modos de Ejecución (Sesión Única vs. Subagentes)

No todos los agentes soportan crear subagentes. Esta skill define **dos modos equivalentes** que producen exactamente los mismos archivos en `./<slug>/pipeline/`:

1. **Modo 1 — Sesión única secuencial (por defecto / universal):** el agente ejecuta las 6 etapas **en orden dentro de la misma sesión**, escribiendo cada archivo JSON y aplicando los mismos criterios de rechazo/corrección, **sin fingir que delegó trabajo a otros agentes**.
2. **Modo 2 — Multi-agente (opcional):** solo si el entorno soporta subagentes (`define_subagent` / `invoke_subagent`) y el usuario lo pide, se delega cada etapa a su rol (`references/subagents_prompts.md`).

### Las 6 Etapas del Flujo

| # | Etapa / Rol | Qué hace | Salida / Gate |
| :-: | :--- | :--- | :--- |
| **1** | **Investigación (`outlier-hunter`)** | Revisa `.video-viral/history.json` para evitar repetición y analiza principios abstractos de ritmo/gancho en el nicho (sin copiar guiones ni estructuras literales). | `01_research_brief.json` |
| **2** | **Guion (`scriptwriter`)** | Redacta el guion escena por escena con 2 ganchos A/B, `verified_facts` con `source_url`, `dramatization_notes`, props visuales y palabras clave. | `02_script_vN.json` |
| **3** | **Evaluación editorial (`script-judge`)** | Evalúa con la **Rúbrica de potencial creativo (0–95%)** y audita fuentes. Si saca `< 85%` o falta alguna fuente verificable → `REHACER` *(máx. 3 rondas)*. | `03_script_review_vN.json` (`APROBADO` / `REHACER`) |
| **4** | **Producción (`video-producer`)** | Solo arranca tras `APROBADO`. Ejecuta `scripts/run_pipeline.py` (voz + timestamps, normalización `-14 LUFS`, render `1080×1920 @ 30fps`). | `output/final.mp4` + `words.json` |
| **5** | **Control de calidad (`video-qc-director`)** | Ejecuta `scripts/qc_check.py` (valida archivos, resolución, fps, códecs, audio, duración y luma inicial) y genera evidencia visual (`contact_sheet.png` + 3 frames) para inspección manual obligatoria. | `05_qc_report.json` (`LISTO` / `CORREGIR`, máx. 3 rondas) |
| **6** | **Paquete de lanzamiento (`launch-analyst`)** | Solo arranca tras `LISTO`. Extrae portada, redacta caption + CTA + hashtags para subida manual y registra la entrada en `.video-viral/history.json`. | `06_launch_pack.json` + `history.json` |

---

## Flujo Ejecutable de Punta a Punta (Estilo F)

Con un guion válido (`script.json`), todo el pipeline técnico corre con un solo comando:

```bash
# Modo completo (usa edge-tts en la nube de Microsoft para la voz)
python3 scripts/run_pipeline.py \
  --script examples/demo_estilo_f/script.json \
  --out-dir ./demo_out

# Modo prueba sin internet (audio sintético local, no envía texto a terceros)
python3 scripts/run_pipeline.py \
  --script examples/demo_estilo_f/script.json \
  --out-dir ./demo_out \
  --mock-tts
```

### Especificación Visual del Estilo F
- **Formato:** `1080×1920 @ 30fps`, `H.264 (yuv420p)` + `AAC 48 kHz` estéreo (`-14 LUFS / -1.5 dBTP`).
- **Captions Karaoke:** centrados arriba (`~14–26%` de altura), 1–4 palabras por tarjeta con salto de línea limpio (sin solapes), palabra activa `#FFFFFF`, pendiente gris claro, y **caja azul de editor** (`#2F6FED` con 8 manijas blancas + círculo de rotación) sobre `highlight_words`.
- **Tarjetas 2D Flat:** en el 60% inferior con push-in sutil (`red_x`, `checklist`, `card`) y cita de fuente visible (`source_label`) cuando se presenta un dato verificable.

---

## Reglas Editoriales y Fuentes para Casos Reales

Cuando el video trate hechos reales, historia, ciencia o noticias:
1. **Cada dato importante requiere fuente verificable:** incluir `source_url` (enlace real y consultable) y `source_label` dentro de `verified_facts`. No inventar estadísticas ni citas.
2. **Separar hechos de dramatización:** cualquier recurso visual simplificado, reconstrucción o diálogo hipotético debe declararse en `dramatization_notes` y nunca presentarse como evidencia documental literal.
3. **Cero plagio de referencias:** al analizar videos de referencia, extraer únicamente principios abstractos (ritmo de cortes, densidad de palabras, contraste visual). **Nunca** copiar frases, giros exactos ni la estructura escena por escena de otro creador.

---

## Control de Calidad Automatizado + Revisión Visual Manual

Ejecuta siempre antes de entregar:

```bash
python3 scripts/qc_check.py \
  --video ./demo_out/final.mp4 \
  --qc-dir ./demo_out/qc \
  --report ./demo_out/05_qc_report.json \
  --require ./demo_out/words.json
```

- **Validación automática (`ffprobe`/`ffmpeg`):** existencia de archivos, `1080×1920`, `30 fps`, `h264/yuv420p`, `aac 48000 Hz`, duración `<= 180 s`, desfase audio/video `< 0.5 s` y fotograma inicial (`t=0.05s`) no negro.
- **Inspección visual manual obligatoria:** abre `qc/contact_sheet.png`, `frame_01_start.png`, `frame_02_mid.png` y `frame_03_end.png` para verificar:
  1. Cero subtítulos encimados o cortados en los bordes.
  2. Contraste legible entre texto, caja azul `#2F6FED` y fondo.
  3. Cero erratas en cifras, nombres propios o etiquetas de fuentes.

---

## Rúbrica de Potencial Creativo (0–95%)

> **Nota de honestidad:** esta puntuación es una **heurística editorial interna** para filtrar borradores flojos y mejorar claridad y ritmo. **Un 85% o más NO predice ni garantiza que un video se hará viral.**

| Pilar | Peso | Qué evalúa |
| :--- | :---: | :--- |
| **1. Gancho 0–3 s (Scroll-Stop)** | 25% | Contraste visual + claridad inmediata en `< 1.5 s` |
| **2. Originalidad / Ángulo propio** | 20% | Enfoque fresco sin clichés ni copia de referencias |
| **3. Ritmo y Estructura** | 20% | Progresión clara, cambios visuales cada 2–4 s, cierre sólido |
| **4. Utilidad / Impulso de guardar** | 20% | Dato verificable, aprendizaje o historia memorable |
| **5. Claridad sin audio** | 10% | Comprensible en 3 s solo con tarjetas + captions |
| **6. Conversación orgánica** | 5% | Pregunta final natural que invite a comentar |

- **85% – 95%:** Aprobado para producción *(tope máximo 95%; nunca inflar)*.
- **< 85%:** `REHACER` con lista concreta de ajustes antes de renderizar.

---

## Plantilla Adicional Documentada: Estilo D (2D Noir en Remotion)

Si ya tienes un proyecto de **Remotion** configurado, puedes aplicar este flujo editorial a un formato 2D Noir (`1080×1920 @ 30fps`, narración en 2.ª persona, paleta negro + rojo carmesí + papel blanco contrastado para documentos y cierre por partes). Los contratos JSON de guion y `qc_check.py` son totalmente reutilizables.

---

## Privacidad y Límites Conocidos

- **`edge-tts` usa la nube de Microsoft:** al ejecutar `tts_palabras.py` sin `--mock`, el texto del guion se envía a los servidores TTS de Microsoft. Si necesitas privacidad estrictamente offline, sustituye el paso de voz por un motor local (ej. `piper`) o usa `--mock` para pruebas.
- **Render en CPU:** `render_estilo_f.py` renderiza en CPU con Pillow + `ffmpeg` (un video corto de 15–60 s suele tardar entre unos segundos y ~2 minutos según resolución y CPU).
- **Sin publicación automática:** la entrega termina en disco (`final.mp4`, `05_qc_report.json`, `06_launch_pack.json`).

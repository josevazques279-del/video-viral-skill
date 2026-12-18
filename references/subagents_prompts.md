# Contratos y Prompts de la Fábrica de 6 Subagentes (`video-viral`)

Este documento define los roles, entradas, salidas JSON y reglas de validación para los 6 subagentes de la skill `video-viral`. Todos los artefactos se guardan en `./<slug>/pipeline/` y no requieren ningún MCP externo de publicación en redes sociales.

---

## 1. `outlier-hunter` (Investigador de Outliers)
- **Objetivo:** Encontrar videos **outliers** (`outlier_ratio >= 5×` sobre la mediana de vistas de su creador) en el nicho elegido y diseccionar su estructura en 5 capas para proponer un tema **100% original** (verificado contra `.video-viral/history.json`).
- **Salida:** `01_outlier_blueprint.json`
```json
{
  "niche": "string",
  "style": "A | B | C | D | E | F | G",
  "outlier_ref": {
    "source_url": "string",
    "views": 0,
    "creator_median_views": 0,
    "outlier_ratio": 5.0
  },
  "layers": {
    "hook_0_3s": "string",
    "structure": "string",
    "visual_and_captions": "string",
    "audio_and_pacing": "string"
  },
  "proposed_topic": {
    "title": "string",
    "angle": "string",
    "target_duration_sec": 60,
    "verified_facts": ["string"]
  }
}
```

---

## 2. `scriptwriter` (Guionista Escena por Escena)
- **Objetivo:** Transformar `01_outlier_blueprint.json` en un guion completo con locución exacta, 2 opciones de gancho A/B, tiempos por escena, indicaciones visuales, palabras clave destacadas y SFX.
- **Salida:** `02_script_vN.json`
```json
{
  "version": 1,
  "style": "F",
  "hooks_ab": ["Gancho A", "Gancho B"],
  "selected_hook": "Gancho A",
  "target_duration_sec": 75,
  "scenes": [
    {
      "id": 1,
      "start_sec": 0.0,
      "end_sec": 3.0,
      "narration": "Texto exacto para TTS",
      "visual": "Descripción visual precisa y cámara",
      "highlight_words": ["PALABRA"],
      "sfx": "whoosh_soft"
    }
  ],
  "cta": "Pregunta orgánica para comentarios"
}
```

---

## 3. `script-judge` (Juez de Retención y Anti-Slop — Solo Lectura)
- **Objetivo:** Auditar `02_script_vN.json` con honestidad brutal usando el **Viral Score (0–95%)** y el checklist Anti-Slop / anti-repetición.
- **Gate:** Si `viral_score < 85` o falla cualquier regla crítica (duración `> 180 s`, gancho débil, dato no verificado, tema repetido) → `verdict: "REHACER"` con lista de cambios concretos de vuelta a `scriptwriter` (máx. 3 rondas).
- **Salida:** `03_script_review_vN.json`
```json
{
  "version": 1,
  "viral_score": 88,
  "breakdown": {
    "hook_0_3s": 23,
    "originality": 18,
    "retention": 18,
    "saves_shares": 17,
    "mute_clarity": 8,
    "organic_comments": 4
  },
  "verdict": "APROBADO | REHACER",
  "critical_issues": [],
  "actionable_fixes": []
}
```

---

## 4. `video-producer` (Productor y Renderizador)
- **Objetivo:** Arranca solo tras `APROBADO`. Genera locución (`scripts/tts_palabras.py`), normaliza audio a `-14 LUFS / -1.5 dBTP` (`48 kHz`), construye la escena en el motor correspondiente (Remotion / Three.js / Blender), renderiza `1080×1920 @ 30fps` y extrae una contact sheet + 3 frames full-res para QA.
- **Salida:** `04_render_manifest.json` + `output/final.mp4` + `qc/contact_sheet.png` + `qc/frame_*.png`.

---

## 5. `video-qc-director` (Control de Calidad Visual y Técnico)
- **Objetivo:** Validar técnicamente con `ffprobe` (`1080×1920`, `30 fps`, `h264/aac 48kHz`, sin fotogramas negros al inicio) e inspeccionar visualmente los frames generados para detectar subtítulos encimados, clipping 3D, texto recortado o desincronización.
- **Gate:** Si encuentra cualquier fallo → `verdict: "CORREGIR"` con lista exacta de arreglos de vuelta a `video-producer` (máx. 3 rondas).
- **Salida:** `05_qc_report_vM.json`
```json
{
  "render_version": 1,
  "ffprobe_ok": true,
  "visual_checks_ok": true,
  "verdict": "LISTO | CORREGIR",
  "defects": []
}
```

---

## 6. `launch-analyst` (Paquete de Lanzamiento y Memoria Local)
- **Objetivo:** Arranca solo tras `LISTO`. Selecciona el mejor frame de portada (`thumb_offset_sec`), redacta caption + CTA + hashtags listos para subir manualmente a TikTok, Reels o Shorts, y registra el video en `.video-viral/history.json` para evitar repeticiones futuras.
- **Importante:** Este agente **nunca** ejecuta publicaciones automáticas ni usa credenciales de redes sociales.
- **Salida:** `06_launch_pack.json` + actualización de `.video-viral/history.json`.

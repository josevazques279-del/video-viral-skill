# Contratos JSON de Etapas (`video-viral`)

Estos contratos funcionan **igual en Modo 1 (sesión única secuencial)** y en **Modo 2 (subagentes opcionales)**. Si tu agente no soporta subagentes, ejecuta cada etapa secuencialmente en la misma conversación y guarda el JSON correspondiente sin simular delegación.

---

## Etapa 1 — Investigación (`01_research_brief.json`)
- **Regla anti-plagio:** extrae solo principios abstractos de ritmo, longitud de gancho o estilo visual; **nunca** copies frases ni la estructura literal escena por escena de otro creador.
```json
{
  "topic": "string",
  "style": "F | D | CLIPS_IA",
  "abstract_craft_notes": {
    "hook_pattern": "string",
    "pacing_seconds_per_cut": "2.5-4.0",
    "visual_notes": "string"
  },
  "verified_facts": [
    {
      "claim": "Dato comprobable",
      "source_url": "https://fuente-verificable.example",
      "source_label": "Organización (Año)"
    }
  ],
  "dramatization_notes": [
    "Qué elementos visuales o narrativos son simplificación o recurso ilustrativo"
  ]
}
```

---

## Etapa 2 — Guion (`02_script_vN.json`)
- Ver ejemplo completo y válido en `examples/demo_estilo_f/script.json`.
- Debe separar explícitamente `verified_facts` (con `source_url` HTTPS y `source_label`) de `dramatization_notes`.

---

## Etapa 3 — Evaluación Editorial (`03_script_review_vN.json`)
- Usa la **Rúbrica de potencial creativo (0–95%)** — heurística editorial interna, **no** predicción de viralidad.
- Ver ejemplos válidos:
  - Aprobado: `examples/demo_estilo_f/expected_review.json`
  - Rechazado: `examples/demo_estilo_f/expected_review_rejected.json`

### Rúbrica Calibrada por Tramos (`script-judge`)

Para reducir variabilidad entre evaluaciones, asigna el puntaje de cada pilar estrictamente dentro del tramo que corresponda:

| Pilar (Máx.) | Bajo | Medio | Alto |
| :--- | :--- | :--- | :--- |
| **1. Gancho 0–3 s (25)** | **0–12:** Abre con cliché (`"¿Sabías que...?"`, `"En el mundo actual..."`), saludo largo o sin contraste visual. | **13–19:** Tema claro en `< 3 s`, pero predecible o con poco contraste visual/verbal. | **20–25:** Patrón de interrupción inmediato en `< 1.5 s` + contraste visual claro y promesa concreta. |
| **2. Originalidad (20)** | **0–9:** Trivia quemada, ángulo genérico o calco de otro video. | **10–15:** Ángulo correcto pero visto frecuentemente en el nicho. | **16–20:** Enfoque propio, giro poco obvio o síntesis fresca con datos verificados. |
| **3. Ritmo y Estructura (20)** | **0–9:** Bloques largos sin cambios visuales (`> 6 s`), relleno o cierre abrupto. | **10–15:** Progresión entendible pero con escenas redundantes o bajón en el medio. | **16–20:** Micro-cortes cada `2–4 s`, tensión sostenida, cero relleno y cierre limpio. |
| **4. Utilidad / Saves (20)** | **0–9:** No deja dato memorable, herramienta ni historia digna de guardar/compartir. | **10–15:** Interesante al verlo pero con poco impulso para guardarlo o reenviarlo. | **16–20:** Alta densidad útil (fuente verificable, comando/pasos concretos o giro memorable). |
| **5. Claridad sin audio (10)** | **0–4:** Incomprensible en silencio; depende solo de la voz o tiene texto saturado. | **5–7:** Se entiende parcialmente en silencio, pero alguna tarjeta es ambigua. | **8–10:** Se entiende en `<= 3 s` en silencio gracias a tarjetas limpias y captions claros. |
| **6. Conversación (5)** | **0–1:** Sin CTA o CTA genérico (`"dale like y sígueme"`). | **2–3:** Pregunta final correcta pero demasiado amplia o poco concreta. | **4–5:** Pregunta específica y orgánica fácil de responder en 1–5 palabras. |

- **Gate obligatorio:** `creative_potential_score >= 85` (tope máximo `95`) **Y** `factual_audit.all_claims_sourced == true` **Y** `factual_audit.facts_separated_from_dramatization == true` **Y** `factual_audit.no_reference_copying == true` → `verdict: "APROBADO"`; en cualquier otro caso → `verdict: "REHACER"` *(máx. 3 rondas)*.

---

## Etapa 4 — Producción (`scripts/run_pipeline.py` o `scripts/concat_clips.py`)
- **Estilo F:**
  ```bash
  python3 scripts/run_pipeline.py --script 02_script_v1.json --out-dir ./output
  ```
- **Modo Clips IA Generativa:**
  ```bash
  python3 scripts/concat_clips.py --clips clip_01.mp4 clip_02.mp4 --out ./output/final.mp4
  ```

---

## Etapa 5 — Control de Calidad (`05_qc_report.json`)
- Automatizado con `scripts/qc_check.py`: valida `ffprobe` (`1080×1920`, `30 fps`, `h264/yuv420p`, `aac 48 kHz`, duración `<= 180 s`, luma inicial) y genera evidencia visual en `qc/contact_sheet.png` + 3 frames clave para inspección manual.
- Gate: `verdict: "LISTO"` o `"CORREGIR"` (máx. 3 rondas).

---

## Etapa 6 — Paquete de Lanzamiento (`06_launch_pack.json`)
- Solo arranca tras `LISTO`. Genera portada, caption, CTA y hashtags para subida **manual** y verifica que `.video-viral/history.json` (ver `examples/history_template.json`) tenga registrada la entrada `VV-XXX`. Nunca auto-publica en redes sociales.

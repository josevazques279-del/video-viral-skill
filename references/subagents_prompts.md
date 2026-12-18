# Contratos JSON de Etapas (`video-viral`)

Estos contratos funcionan **igual en Modo 1 (sesión única secuencial)** y en **Modo 2 (subagentes opcionales)**. Si tu agente no soporta subagentes, ejecuta cada etapa secuencialmente en la misma conversación y guarda el JSON correspondiente sin simular delegación.

---

## Etapa 1 — Investigación (`01_research_brief.json`)
- **Regla anti-plagio:** extrae solo principios abstractos de ritmo, longitud de gancho o estilo visual; **nunca** copies frases ni la estructura literal escena por escena de otro creador.
```json
{
  "topic": "string",
  "style": "F",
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
- Debe separar explícitamente `verified_facts` (con `source_url`) de `dramatization_notes`.

---

## Etapa 3 — Evaluación Editorial (`03_script_review_vN.json`)
- Usa la **Rúbrica de potencial creativo (0–95%)** — heurística editorial interna, **no** predicción de viralidad.
- Ver ejemplo válido en `examples/demo_estilo_f/expected_review.json`.
- Gate: `creative_potential_score >= 85` AND `factual_audit.all_claims_sourced == true` AND `factual_audit.facts_separated_from_dramatization == true` AND `factual_audit.no_reference_copying == true` → `verdict: "APROBADO"`, si no `verdict: "REHACER"` (máx. 3 rondas).

---

## Etapa 4 — Producción (`scripts/run_pipeline.py`)
- Ejecuta el pipeline real de Estilo F:
  ```bash
  python3 scripts/run_pipeline.py --script 02_script_v1.json --out-dir ./output
  ```
- Salidas: `final.mp4`, `words.json`, `audio_norm.wav`.

---

## Etapa 5 — Control de Calidad (`05_qc_report.json`)
- Automatizado con `scripts/qc_check.py`: valida `ffprobe` (`1080×1920`, `30 fps`, `h264/yuv420p`, `aac 48 kHz`, duración `<= 180 s`, luma inicial) y genera evidencia visual en `qc/contact_sheet.png` + 3 frames clave para inspección manual.
- Gate: `verdict: "LISTO"` o `"CORREGIR"` (máx. 3 rondas).

---

## Etapa 6 — Paquete de Lanzamiento (`06_launch_pack.json`)
- Solo arranca tras `LISTO`. Genera portada, caption, CTA y hashtags para subida **manual** y actualiza `.video-viral/history.json`. Nunca auto-publica en redes sociales.

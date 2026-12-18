#!/usr/bin/env python3
"""Ejecuta de principio a fin el flujo ejecutable del Estilo F:
validación previa de script.json -> chequeo anti-repetición en history.json ->
locución + palabras.json -> mezcla con música opcional (ducking + fade-out) y
normalización -14 LUFS -> render MP4 -> QC automatizado -> registro en history.json.

Uso:
    python3 scripts/run_pipeline.py \
      --script examples/demo_estilo_f/script.json \
      --out-dir ./demo_out \
      [--music fondo.mp3] \
      [--history .video-viral/history.json] \
      [--allow-duplicate] \
      [--font /ruta/fuente.ttf] \
      [--mock-tts]
"""

import argparse
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "untitled"


def validate_script_data(script_data: dict) -> list[str]:
    """Valida estructura mínima, fuentes verificables y duración máxima antes de producir."""
    errors: list[str] = []

    scenes = script_data.get("scenes")
    if not isinstance(scenes, list) or len(scenes) == 0:
        errors.append("`scenes` debe ser una lista no vacía.")
    else:
        for idx, sc in enumerate(scenes, start=1):
            if not isinstance(sc, dict) or not str(sc.get("narration", "")).strip():
                errors.append(f"Escena {idx} sin `narration` válida.")

    verified_facts = script_data.get("verified_facts")
    if not isinstance(verified_facts, list) or len(verified_facts) == 0:
        errors.append("`verified_facts` debe ser una lista no vacía con fuentes verificables.")
    else:
        for idx, fact in enumerate(verified_facts, start=1):
            if not isinstance(fact, dict):
                errors.append(f"verified_facts[{idx}] debe ser un objeto.")
                continue
            url = str(fact.get("source_url", "")).strip()
            label = str(fact.get("source_label", "")).strip()
            if not url.startswith("https://"):
                errors.append(f"verified_facts[{idx}].source_url debe empezar por 'https://' (recibido: {url!r}).")
            if not label:
                errors.append(f"verified_facts[{idx}].source_label es obligatorio.")

    if "dramatization_notes" not in script_data or not isinstance(script_data["dramatization_notes"], list):
        errors.append("`dramatization_notes` debe estar presente como lista (puede ser vacía si no hay dramatización).")

    if "target_duration_sec" in script_data:
        try:
            target = float(script_data["target_duration_sec"])
            if target > 180.0:
                errors.append(f"`target_duration_sec` ({target}s) supera el máximo permitido de 180s.")
        except (TypeError, ValueError):
            errors.append("`target_duration_sec` debe ser numérico.")

    return errors


def load_history(history_path: Path) -> dict:
    if not history_path.exists():
        return {"schema_version": 1, "entries": []}
    data = json.loads(history_path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return {"schema_version": 1, "entries": data}
    data.setdefault("schema_version", 1)
    data.setdefault("entries", [])
    return data


def check_duplicate(history: dict, title: str, slug: str) -> dict | None:
    norm_title = title.strip().lower()
    norm_slug = slug.strip().lower()
    for entry in history.get("entries", []):
        if (
            str(entry.get("title", "")).strip().lower() == norm_title
            or str(entry.get("slug", "")).strip().lower() == norm_slug
        ):
            return entry
    return None


def next_video_id(history: dict) -> str:
    max_num = 0
    for entry in history.get("entries", []):
        m = re.match(r"^VV-(\d+)$", str(entry.get("id", "")))
        if m:
            max_num = max(max_num, int(m.group(1)))
    return f"VV-{max_num + 1:03d}"


def get_duration(media_path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        text=True,
    ).strip()
    return float(out)


def mix_and_normalize_audio(voice_path: Path, out_wav: Path, music_path: Path | None = None) -> None:
    """Normaliza voz (y mezcla música opcional con ducking + fade-out) a -14 LUFS / -1.5 dBTP, 48 kHz estéreo."""
    if music_path is None:
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(voice_path),
                "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                "-ar", "48000",
                "-ac", "2",
                str(out_wav),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return

    if not music_path.exists():
        raise FileNotFoundError(f"No existe el archivo de música: {music_path}")

    voice_dur = get_duration(voice_path)
    fade_dur = min(1.5, max(0.3, voice_dur * 0.15))
    fade_start = max(0.0, voice_dur - fade_dur)

    filter_complex = (
        "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[v_mix][v_sc];"
        f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,"
        f"atrim=0:{voice_dur:.3f},asetpts=PTS-STARTPTS,"
        f"volume=0.22,afade=t=out:st={fade_start:.3f}:d={fade_dur:.3f}[m_base];"
        "[m_base][v_sc]sidechaincompress=threshold=0.03:ratio=6:attack=25:release=250[m_duck];"
        "[v_mix][m_duck]amix=inputs=2:duration=first:dropout_transition=2,"
        "loudnorm=I=-14:TP=-1.5:LRA=11[out]"
    )

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(voice_path),
            "-stream_loop", "-1",
            "-i", str(music_path),
            "-filter_complex", filter_complex,
            "-map", "[out]",
            "-ar", "48000",
            "-ac", "2",
            str(out_wav),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Pipeline ejecutable de punta a punta para Estilo F.")
    parser.add_argument("--script", type=Path, required=True, help="Archivo script.json de entrada.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Directorio de salida del pipeline.")
    parser.add_argument("--voice", default="es-MX-JorgeNeural", help="Voz edge-tts (si no se usa --mock-tts).")
    parser.add_argument("--rate", default="+5%", help="Velocidad edge-tts.")
    parser.add_argument("--mock-tts", action="store_true", help="Usa TTS sintético offline en lugar de Microsoft edge-tts.")
    parser.add_argument("--music", type=Path, default=None, help="Archivo de música de fondo opcional (ducking + fade-out).")
    parser.add_argument("--history", type=Path, default=Path(".video-viral/history.json"), help="Ruta al historial anti-repetición.")
    parser.add_argument("--allow-duplicate", action="store_true", help="Permite producir aunque el título/slug ya exista en history.json.")
    parser.add_argument("--font", type=Path, default=None, help="Ruta opcional a archivo .ttf/.otf para render_estilo_f.py.")
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    args = parser.parse_args()

    if not args.script.exists():
        print(f"Error: no existe {args.script}", file=sys.stderr)
        return 1

    script_data = json.loads(args.script.read_text(encoding="utf-8"))

    # 0. Validación previa de script.json
    validation_errors = validate_script_data(script_data)
    if validation_errors:
        print("Error de validación en script.json:", file=sys.stderr)
        for err in validation_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    title = str(script_data.get("title") or args.script.stem).strip()
    slug = str(script_data.get("slug") or slugify(title)).strip()
    style = str(script_data.get("style") or "F").strip()

    # 0b. Chequeo anti-repetición en history.json
    history = load_history(args.history)
    existing = check_duplicate(history, title, slug)
    if existing and not args.allow_duplicate:
        print(
            f"Error: el tema '{title}' (slug '{slug}') ya existe en {args.history} "
            f"(id={existing.get('id')}). Usa --allow-duplicate si quieres forzarlo.",
            file=sys.stderr,
        )
        return 1

    scenes = script_data["scenes"]
    args.out_dir.mkdir(parents=True, exist_ok=True)
    narration_txt = args.out_dir / "narration.txt"
    narration_txt.write_text(" ".join(s["narration"].strip() for s in scenes), encoding="utf-8")

    raw_audio = args.out_dir / ("voice_raw.wav" if args.mock_tts else "voice_raw.mp3")
    words_json = args.out_dir / "words.json"
    norm_audio = args.out_dir / "audio_norm.wav"
    final_mp4 = args.out_dir / "final.mp4"
    qc_dir = args.out_dir / "qc"
    qc_report_path = args.out_dir / "05_qc_report.json"

    # 1. Voz + timestamps por palabra
    tts_cmd = [
        sys.executable,
        str(SCRIPTS_DIR / "tts_palabras.py"),
        str(narration_txt),
        str(raw_audio),
        str(words_json),
        args.voice,
        args.rate,
    ]
    if args.mock_tts:
        tts_cmd.append("--mock")
    subprocess.run(tts_cmd, check=True)

    # 2. Mezcla de música opcional (ducking + fade-out) y normalización -14 LUFS / -1.5 dBTP
    mix_and_normalize_audio(raw_audio, norm_audio, music_path=args.music)

    # 3. Render Estilo F
    render_cmd = [
        sys.executable,
        str(SCRIPTS_DIR / "render_estilo_f.py"),
        "--script", str(args.script),
        "--words", str(words_json),
        "--audio", str(norm_audio),
        "--out", str(final_mp4),
        "--width", str(args.width),
        "--height", str(args.height),
        "--fps", str(args.fps),
    ]
    if args.font is not None:
        render_cmd.extend(["--font", str(args.font)])
    subprocess.run(render_cmd, check=True)

    # 4. Control de calidad automatizado
    subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "qc_check.py"),
            "--video", str(final_mp4),
            "--qc-dir", str(qc_dir),
            "--report", str(qc_report_path),
            "--width", str(args.width),
            "--height", str(args.height),
            "--fps", str(args.fps),
            "--require", str(words_json),
        ],
        check=True,
    )

    # 5. Registrar en history.json solo cuando QC termina en LISTO
    qc_report = json.loads(qc_report_path.read_text(encoding="utf-8"))
    if qc_report.get("verdict") == "LISTO":
        new_entry = {
            "id": next_video_id(history),
            "date": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "title": title,
            "slug": slug,
            "style": style,
            "duration_sec": qc_report.get("metrics", {}).get("duration_sec", 0.0),
            "video_path": str(final_mp4),
        }
        history["entries"].append(new_entry)
        args.history.parent.mkdir(parents=True, exist_ok=True)
        args.history.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Historial actualizado ({new_entry['id']}) -> {args.history}")

    print(f"\nPipeline completo OK:\n  Video: {final_mp4}\n  QC:    {qc_report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

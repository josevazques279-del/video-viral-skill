#!/usr/bin/env python3
"""Ejecuta de principio a fin el flujo ejecutable del Estilo F:
guion.json -> locución + palabras.json -> normalización de audio -> render MP4 -> QC automatizado.

Uso:
    python3 scripts/run_pipeline.py --script examples/demo_estilo_f/script.json --out-dir ./demo_out --mock-tts
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent


def main() -> int:
    parser = argparse.ArgumentParser(description="Pipeline ejecutable de punta a punta para Estilo F.")
    parser.add_argument("--script", type=Path, required=True, help="Archivo script.json de entrada.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Directorio de salida del pipeline.")
    parser.add_argument("--voice", default="es-MX-JorgeNeural", help="Voz edge-tts (si no se usa --mock-tts).")
    parser.add_argument("--rate", default="+5%", help="Velocidad edge-tts.")
    parser.add_argument("--mock-tts", action="store_true", help="Usa TTS sintético offline en lugar de Microsoft edge-tts.")
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    args = parser.parse_args()

    script_data = json.loads(args.script.read_text(encoding="utf-8"))
    scenes = script_data.get("scenes", [])
    if not scenes:
        print("Error: script.json no contiene escenas.", file=sys.stderr)
        return 1

    args.out_dir.mkdir(parents=True, exist_ok=True)
    narration_txt = args.out_dir / "narration.txt"
    narration_txt.write_text(" ".join(s["narration"].strip() for s in scenes), encoding="utf-8")

    raw_audio = args.out_dir / ("voice_raw.wav" if args.mock_tts else "voice_raw.mp3")
    words_json = args.out_dir / "words.json"
    norm_audio = args.out_dir / "audio_norm.wav"
    final_mp4 = args.out_dir / "final.mp4"
    qc_dir = args.out_dir / "qc"
    qc_report = args.out_dir / "05_qc_report.json"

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

    # 2. Normalización de audio a -14 LUFS / -1.5 dBTP, 48 kHz estéreo
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(raw_audio),
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-ar", "48000",
            "-ac", "2",
            str(norm_audio),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # 3. Render Estilo F
    subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "render_estilo_f.py"),
            "--script", str(args.script),
            "--words", str(words_json),
            "--audio", str(norm_audio),
            "--out", str(final_mp4),
            "--width", str(args.width),
            "--height", str(args.height),
            "--fps", str(args.fps),
        ],
        check=True,
    )

    # 4. Control de calidad automatizado
    subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "qc_check.py"),
            "--video", str(final_mp4),
            "--qc-dir", str(qc_dir),
            "--report", str(qc_report),
            "--width", str(args.width),
            "--height", str(args.height),
            "--fps", str(args.fps),
            "--require", str(words_json),
        ],
        check=True,
    )

    print(f"\nPipeline completo OK:\n  Video: {final_mp4}\n  QC:    {qc_report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

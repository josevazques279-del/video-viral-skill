#!/usr/bin/env python3
"""Control de calidad automatizado (técnico + generación de evidencia visual).

Valida con ffprobe/ffmpeg:
  - Existencia de archivos esperados
  - Resolución, FPS, códec de video (h264 / yuv420p) y audio (aac / 48 kHz)
  - Duración <= 180s y sincronía audio/video
  - Que el fotograma inicial (t=0.05s) no sea negro

Además extrae evidencia visual (`contact_sheet.png` + 3 frames clave) y guarda
`qc_report.json` con una lista explícita de puntos para revisión visual manual.

Uso:
    python3 scripts/qc_check.py --video out/final.mp4 --qc-dir out/qc --report out/05_qc_report.json
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image


def run_ffprobe(video_path: Path) -> dict:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_format",
        "-show_streams",
        "-of", "json",
        str(video_path),
    ]
    raw = subprocess.check_output(cmd, text=True)
    return json.loads(raw)


def parse_fps(rate_str: str) -> float:
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        return float(num) / max(1.0, float(den))
    return float(rate_str)


def extract_frame(video_path: Path, timestamp: float, out_png: Path) -> None:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-ss", f"{max(0.0, timestamp):.3f}",
        "-i", str(video_path),
        "-frames:v", "1",
        "-q:v", "2",
        str(out_png),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def make_contact_sheet(video_path: Path, duration: float, out_png: Path, cols: int = 3, rows: int = 2) -> None:
    count = cols * rows
    tmp_dir = out_png.parent / "_tmp_sheet"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tiles = []
    for i in range(count):
        ts = (duration * (i + 0.5)) / count
        p = tmp_dir / f"tile_{i:02d}.png"
        extract_frame(video_path, ts, p)
        if p.exists():
            im = Image.open(p).convert("RGB")
            im.thumbnail((360, 640))
            tiles.append(im)
        p.unlink(missing_ok=True)
    try:
        tmp_dir.rmdir()
    except OSError:
        pass

    if not tiles:
        return
    tw, th = tiles[0].size
    sheet = Image.new("RGB", (tw * cols, th * rows), (12, 16, 28))
    for idx, tile in enumerate(tiles):
        r, c = divmod(idx, cols)
        sheet.paste(tile, (c * tw, r * th))
    sheet.save(out_png)


def mean_luma(png_path: Path) -> float:
    im = Image.open(png_path).convert("L")
    pixels = list(im.getdata())
    return sum(pixels) / max(1, len(pixels))


def run_qc(
    video_path: Path,
    qc_dir: Path,
    report_path: Path,
    expected_width: int = 1080,
    expected_height: int = 1920,
    expected_fps: int = 30,
    max_duration: float = 180.0,
    required_files: list[Path] | None = None,
) -> dict:
    defects: list[str] = []

    if not video_path.exists():
        defects.append(f"No existe el video: {video_path}")
        report = {"verdict": "CORREGIR", "ffprobe_ok": False, "defects": defects}
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        return report

    for req in required_files or []:
        if not req.exists():
            defects.append(f"Falta archivo esperado: {req}")

    probe = run_ffprobe(video_path)
    streams = probe.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    if not v_stream:
        defects.append("El archivo no contiene pista de video.")
    if not a_stream:
        defects.append("El archivo no contiene pista de audio.")

    v_dur = float(v_stream.get("duration", probe["format"].get("duration", 0))) if v_stream else 0.0
    a_dur = float(a_stream.get("duration", v_dur)) if a_stream else 0.0

    if v_stream:
        w = int(v_stream.get("width", 0))
        h = int(v_stream.get("height", 0))
        fps = parse_fps(v_stream.get("r_frame_rate", "0/1"))
        v_codec = v_stream.get("codec_name", "")
        pix_fmt = v_stream.get("pix_fmt", "")

        if (w, h) != (expected_width, expected_height):
            defects.append(f"Resolución {w}x{h} != esperada {expected_width}x{expected_height}.")
        if abs(fps - expected_fps) > 0.5:
            defects.append(f"FPS {fps:.2f} != esperado {expected_fps}.")
        if v_codec != "h264":
            defects.append(f"Códec de video '{v_codec}' != 'h264'.")
        if pix_fmt != "yuv420p":
            defects.append(f"Formato de píxel '{pix_fmt}' != 'yuv420p'.")

    if a_stream:
        a_codec = a_stream.get("codec_name", "")
        sample_rate = int(a_stream.get("sample_rate", 0))
        if a_codec != "aac":
            defects.append(f"Códec de audio '{a_codec}' != 'aac'.")
        if sample_rate != 48000:
            defects.append(f"Sample rate de audio {sample_rate} Hz != 48000 Hz.")

    if v_dur <= 0 or v_dur > max_duration:
        defects.append(f"Duración {v_dur:.2f}s fuera de rango (0 < d <= {max_duration}s).")
    if a_stream and abs(v_dur - a_dur) > 0.5:
        defects.append(f"Desfase audio/video excesivo: video={v_dur:.2f}s, audio={a_dur:.2f}s.")

    # Extraer evidencia visual
    qc_dir.mkdir(parents=True, exist_ok=True)
    f_start = qc_dir / "frame_01_start.png"
    f_mid = qc_dir / "frame_02_mid.png"
    f_end = qc_dir / "frame_03_end.png"
    sheet = qc_dir / "contact_sheet.png"

    extract_frame(video_path, min(0.05, v_dur * 0.1), f_start)
    extract_frame(video_path, v_dur * 0.5, f_mid)
    extract_frame(video_path, max(0.0, v_dur * 0.88), f_end)
    make_contact_sheet(video_path, v_dur, sheet)

    start_luma = mean_luma(f_start) if f_start.exists() else 0.0
    if start_luma < 8.0:
        defects.append(f"Fotograma inicial demasiado oscuro/negro (luma={start_luma:.1f}).")

    report = {
        "video_path": str(video_path),
        "ffprobe_ok": len(defects) == 0,
        "verdict": "LISTO" if len(defects) == 0 else "CORREGIR",
        "metrics": {
            "width": int(v_stream.get("width", 0)) if v_stream else 0,
            "height": int(v_stream.get("height", 0)) if v_stream else 0,
            "fps": round(parse_fps(v_stream.get("r_frame_rate", "0/1")), 2) if v_stream else 0.0,
            "video_codec": v_stream.get("codec_name", "") if v_stream else "",
            "pix_fmt": v_stream.get("pix_fmt", "") if v_stream else "",
            "audio_codec": a_stream.get("codec_name", "") if a_stream else "",
            "audio_sample_rate": int(a_stream.get("sample_rate", 0)) if a_stream else 0,
            "duration_sec": round(v_dur, 3),
            "start_frame_luma": round(start_luma, 2),
        },
        "visual_evidence": {
            "contact_sheet": str(sheet),
            "frame_start": str(f_start),
            "frame_mid": str(f_mid),
            "frame_end": str(f_end),
        },
        "manual_visual_checklist": [
            "Abrir contact_sheet.png y los 3 frames clave para confirmar que no hay subtítulos encimados.",
            "Confirmar márgenes seguros en los bordes laterales y superior (sin recortes en móvil).",
            "Verificar contraste legible entre texto, caja azul #2F6FED y fondo.",
            "Confirmar que no hay erratas en nombres, cifras ni citas de fuentes.",
        ],
        "defects": defects,
    }

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"QC verdict: {report['verdict']} ({len(defects)} defectos) -> {report_path}")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Valida un render con ffprobe y genera evidencia visual.")
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--qc-dir", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--max-duration", type=float, default=180.0)
    parser.add_argument("--require", type=Path, action="append", default=[], help="Archivos extra que deben existir.")
    args = parser.parse_args()

    report = run_qc(
        video_path=args.video,
        qc_dir=args.qc_dir,
        report_path=args.report,
        expected_width=args.width,
        expected_height=args.height,
        expected_fps=args.fps,
        max_duration=args.max_duration,
        required_files=args.require,
    )
    return 0 if report["verdict"] == "LISTO" else 2


if __name__ == "__main__":
    raise SystemExit(main())

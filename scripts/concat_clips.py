#!/usr/bin/env python3
"""Une una lista ordenada de clips .mp4 (Modo Clips IA Generativa), normaliza resolución
(1080x1920 @ 30fps, h264/yuv420p, aac 48 kHz), mezcla música opcional (con ducking
automático `sidechaincompress` o volumen fijo configurable) y normaliza el audio final
a -14 LUFS / -1.5 dBTP, dejando el archivo listo para `scripts/qc_check.py`.

Soporta validación de plan (`--plan 04_clips_plan.json`) e integración anti-repetición
con `.video-viral/history.json` (`--history`, `--allow-duplicate`).

Uso:
    python3 scripts/concat_clips.py \
      --clips clip1.mp4 clip2.mp4 \
      --out output/final.mp4 \
      [--music fondo.mp3] [--ducking | --fixed-music-volume] [--music-volume 0.25] \
      [--plan 04_clips_plan.json] [--history .video-viral/history.json] [--allow-duplicate]
"""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))
from _common import (
    append_history_entry,
    check_duplicate,
    load_history,
    run_ffmpeg,
    slugify,
)


def validate_clips_plan(plan_path: Path) -> tuple[dict, list[Path]]:
    """Valida estructura básica de 04_clips_plan.json y existencia de cada clip."""
    if not plan_path.exists():
        raise FileNotFoundError(f"No existe el plan de clips: {plan_path}")

    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if not isinstance(plan, dict):
        raise ValueError("El plan JSON debe ser un objeto.")

    clips_spec = plan.get("clips")
    if not isinstance(clips_spec, list) or len(clips_spec) == 0:
        raise ValueError("El plan JSON debe contener una lista no vacía en `clips`.")

    sorted_specs = sorted(clips_spec, key=lambda c: c.get("order", 0) if isinstance(c, dict) else 0)
    resolved: list[Path] = []
    for idx, item in enumerate(sorted_specs, start=1):
        if not isinstance(item, dict) or not str(item.get("file", "")).strip():
            raise ValueError(f"clips[{idx}] debe ser un objeto con campo `file` no vacío.")
        raw_path = Path(str(item["file"]))
        candidate = raw_path if raw_path.is_absolute() else (plan_path.parent / raw_path)
        if not candidate.exists() and raw_path.exists():
            candidate = raw_path
        if not candidate.exists():
            raise FileNotFoundError(f"No existe el clip declarado en el plan: {item['file']} (buscado en {candidate})")
        resolved.append(candidate)

    return plan, resolved


def has_audio_stream(video_path: Path) -> bool:
    proc = run_ffmpeg(
        [
            "ffprobe",
            "-v", "error",
            "-select_streams", "a",
            "-show_entries", "stream=codec_type",
            "-of", "json",
            str(video_path),
        ],
        context="ffprobe audio stream",
    )
    return len(json.loads(proc.stdout).get("streams", [])) > 0


def get_duration(media_path: Path) -> float:
    proc = run_ffmpeg(
        [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(media_path),
        ],
        context="ffprobe duration",
    )
    return float(proc.stdout.strip())


def normalize_clip(src: Path, dst: Path, width: int, height: int, fps: int) -> bool:
    """Normaliza cada clip a resolución vertical, fps, h264/yuv420p y audio 48 kHz estéreo.

    Devuelve True si el clip original tenía pista de audio.
    """
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},fps={fps},setsar=1,format=yuv420p"
    )
    had_audio = has_audio_stream(src)
    if had_audio:
        cmd = [
            "ffmpeg", "-y",
            "-i", str(src),
            "-vf", vf,
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
            str(dst),
        ]
    else:
        dur = get_duration(src)
        cmd = [
            "ffmpeg", "-y",
            "-i", str(src),
            "-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
            "-vf", vf,
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
            "-shortest",
            str(dst),
        ]
    run_ffmpeg(cmd, context=f"ffmpeg normalize_clip ({src.name})")
    return had_audio


def concat_clips(
    clips: list[Path],
    out_path: Path,
    music_path: Path | None = None,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    ducking: bool = True,
    music_volume: float = 0.25,
) -> None:
    if not clips:
        raise ValueError("Debes proporcionar al menos un clip .mp4.")
    for c in clips:
        if not c.exists():
            raise FileNotFoundError(f"No existe el clip: {c}")
    if music_path is not None and not music_path.exists():
        raise FileNotFoundError(f"No existe el archivo de música: {music_path}")

    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        norm_paths: list[Path] = []
        any_voice_audio = False
        for idx, clip in enumerate(clips):
            dst = tmp_dir / f"norm_{idx:03d}.mp4"
            if normalize_clip(clip, dst, width=width, height=height, fps=fps):
                any_voice_audio = True
            norm_paths.append(dst)

        list_file = tmp_dir / "concat.txt"
        list_file.write_text(
            "\n".join(
                f"file '{p.resolve().as_posix().replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}'"
                for p in norm_paths
            )
            + "\n",
            encoding="utf-8",
        )

        merged = tmp_dir / "merged.mp4"
        run_ffmpeg(
            [
                "ffmpeg", "-y",
                "-f", "concat", "-safe", "0",
                "-i", str(list_file),
                "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
                str(merged),
            ],
            context="ffmpeg concat clips",
        )

        total_dur = get_duration(merged)
        if music_path is None:
            # Si todos los clips eran mudos o tienen pista totalmente silenciosa, loudnorm puede emitir NaN/+-Inf en ffmpeg
            if any_voice_audio:
                try:
                    run_ffmpeg(
                        [
                            "ffmpeg", "-y",
                            "-i", str(merged),
                            "-c:v", "copy",
                            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                            "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
                            "-movflags", "+faststart",
                            str(out_path),
                        ],
                        context="ffmpeg loudnorm concat",
                    )
                except RuntimeError as exc:
                    if "NaN" not in str(exc) and "Inf" not in str(exc):
                        raise
                    run_ffmpeg(
                        [
                            "ffmpeg", "-y",
                            "-i", str(merged),
                            "-c:v", "copy",
                            "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
                            "-movflags", "+faststart",
                            str(out_path),
                        ],
                        context="ffmpeg concat fallback sin loudnorm (pista silenciosa)",
                    )
            else:
                run_ffmpeg(
                    [
                        "ffmpeg", "-y",
                        "-i", str(merged),
                        "-c:v", "copy",
                        "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
                        "-movflags", "+faststart",
                        str(out_path),
                    ],
                    context="ffmpeg concat sin audio original",
                )
        else:
            fade_dur = min(1.5, max(0.3, total_dur * 0.15))
            fade_start = max(0.0, total_dur - fade_dur)
            vol = max(0.02, min(1.0, float(music_volume)))
            use_ducking = ducking and any_voice_audio

            if use_ducking:
                filter_complex = (
                    "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[a_mix][a_sc];"
                    f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,"
                    f"atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,"
                    f"volume={vol:.3f},afade=t=out:st={fade_start:.3f}:d={fade_dur:.3f}[m_base];"
                    "[m_base][a_sc]sidechaincompress=threshold=0.03:ratio=6:attack=25:release=250[m_duck];"
                    "[a_mix][m_duck]amix=inputs=2:duration=first:dropout_transition=2,"
                    "loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
                )
            else:
                filter_complex = (
                    "[0:a]aformat=sample_rates=48000:channel_layouts=stereo[a0];"
                    f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,"
                    f"atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,"
                    f"volume={vol:.3f},afade=t=out:st={fade_start:.3f}:d={fade_dur:.3f}[m0];"
                    "[a0][m0]amix=inputs=2:duration=first:dropout_transition=2,"
                    "loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
                )

            run_ffmpeg(
                [
                    "ffmpeg", "-y",
                    "-i", str(merged),
                    "-stream_loop", "-1",
                    "-i", str(music_path),
                    "-filter_complex", filter_complex,
                    "-map", "0:v:0",
                    "-map", "[aout]",
                    "-c:v", "copy",
                    "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
                    "-movflags", "+faststart",
                    str(out_path),
                ],
                context="ffmpeg mezcla concat+música",
            )

    print(f"OK [concat_clips]: {len(clips)} clips -> {out_path} ({width}x{height} @ {fps}fps)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Une clips .mp4 en 9:16 normalizado y audio -14 LUFS.")
    parser.add_argument("--clips", type=Path, nargs="+", default=None, help="Lista ordenada de clips .mp4.")
    parser.add_argument("--plan", type=Path, default=None, help="Ruta opcional a 04_clips_plan.json.")
    parser.add_argument("--out", type=Path, required=True, help="Ruta del video final .mp4.")
    parser.add_argument("--music", type=Path, default=None, help="Música de fondo opcional.")
    parser.add_argument("--music-volume", type=float, default=0.25, help="Volumen base de la música (0.02–1.0).")
    duck_group = parser.add_mutually_exclusive_group()
    duck_group.add_argument("--ducking", dest="ducking", action="store_true", default=True, help="Activa ducking automático sobre voz (por defecto).")
    duck_group.add_argument("--fixed-music-volume", dest="ducking", action="store_false", help="Desactiva ducking y usa volumen fijo.")
    parser.add_argument("--history", type=Path, default=None, help="Ruta opcional a .video-viral/history.json.")
    parser.add_argument("--allow-duplicate", action="store_true", help="Permite producir aunque el título/slug ya exista.")
    parser.add_argument("--title", default=None, help="Título del video para history.json.")
    parser.add_argument("--slug", default=None, help="Slug del video para history.json.")
    parser.add_argument("--qc-dir", type=Path, default=None, help="Directorio de evidencia QC (opcional).")
    parser.add_argument("--qc-report", type=Path, default=None, help="Ruta del reporte 05_qc_report.json (opcional).")
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    args = parser.parse_args()

    plan_data: dict = {}
    clips: list[Path] = []
    if args.plan is not None:
        plan_data, clips = validate_clips_plan(args.plan)
    if args.clips is not None:
        clips = list(args.clips)
    if not clips:
        print("Error: debes pasar --clips o --plan con clips válidos.", file=sys.stderr)
        return 1

    title = str(args.title or plan_data.get("title") or args.out.stem).strip()
    slug = str(args.slug or plan_data.get("slug") or slugify(title)).strip()

    history = None
    if args.history is not None:
        history = load_history(args.history)
        existing = check_duplicate(history, title, slug)
        if existing and not args.allow_duplicate:
            print(
                f"Error: el tema '{title}' (slug '{slug}') ya existe en {args.history} "
                f"(id={existing.get('id')}). Usa --allow-duplicate si quieres forzarlo.",
                file=sys.stderr,
            )
            return 1

    concat_clips(
        clips=clips,
        out_path=args.out,
        music_path=args.music,
        width=args.width,
        height=args.height,
        fps=args.fps,
        ducking=args.ducking,
        music_volume=args.music_volume,
    )

    # Si se pidió history o qc-report, validar con qc_check.py antes de registrar en history.json
    if args.history is not None or args.qc_report is not None:
        qc_dir = args.qc_dir or (args.out.parent / "qc")
        qc_report_path = args.qc_report or (args.out.parent / "05_qc_report.json")
        qc_proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "qc_check.py"),
                "--video", str(args.out),
                "--qc-dir", str(qc_dir),
                "--report", str(qc_report_path),
                "--width", str(args.width),
                "--height", str(args.height),
                "--fps", str(args.fps),
            ],
            check=False,
        )
        if qc_proc.returncode != 0:
            print(
                f"QC devolvió código {qc_proc.returncode} (ver {qc_report_path}). No se registró en {args.history}.",
                file=sys.stderr,
            )
            return qc_proc.returncode
        qc_report = json.loads(qc_report_path.read_text(encoding="utf-8"))
        if args.history is not None and history is not None and qc_report.get("verdict") == "LISTO":
            entry = append_history_entry(
                args.history,
                history,
                title=title,
                slug=slug,
                style=str(plan_data.get("mode") or "CLIPS_IA"),
                duration_sec=qc_report.get("metrics", {}).get("duration_sec", 0.0),
                video_path=args.out,
            )
            print(f"Historial actualizado ({entry['id']}) -> {args.history}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

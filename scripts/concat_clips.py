#!/usr/bin/env python3
"""Une una lista ordenada de clips .mp4 (Modo Clips IA Generativa), normaliza resolución
(1080x1920 @ 30fps, h264/yuv420p, aac 48 kHz), mezcla música opcional y normaliza el audio
final a -14 LUFS / -1.5 dBTP, dejando el archivo listo para `scripts/qc_check.py`.

Uso:
    python3 scripts/concat_clips.py \
      --clips clip1.mp4 clip2.mp4 clip3.mp4 \
      --out output/final.mp4 \
      [--music fondo.mp3] \
      [--width 1080 --height 1920 --fps 30]
"""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def has_audio_stream(video_path: Path) -> bool:
    raw = subprocess.check_output(
        [
            "ffprobe",
            "-v", "error",
            "-select_streams", "a",
            "-show_entries", "stream=codec_type",
            "-of", "json",
            str(video_path),
        ],
        text=True,
    )
    return len(json.loads(raw).get("streams", [])) > 0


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


def normalize_clip(src: Path, dst: Path, width: int, height: int, fps: int) -> None:
    """Normaliza cada clip a resolución vertical, fps, h264/yuv420p y audio 48 kHz estéreo."""
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},fps={fps},setsar=1,format=yuv420p"
    )
    if has_audio_stream(src):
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
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def concat_clips(
    clips: list[Path],
    out_path: Path,
    music_path: Path | None = None,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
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
        for idx, clip in enumerate(clips):
            dst = tmp_dir / f"norm_{idx:03d}.mp4"
            normalize_clip(clip, dst, width=width, height=height, fps=fps)
            norm_paths.append(dst)

        list_file = tmp_dir / "concat.txt"
        list_file.write_text(
            "\n".join(f"file '{p.resolve().as_posix()}'" for p in norm_paths) + "\n",
            encoding="utf-8",
        )

        merged = tmp_dir / "merged.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-f", "concat", "-safe", "0",
                "-i", str(list_file),
                "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
                str(merged),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        total_dur = get_duration(merged)
        if music_path is None:
            subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-i", str(merged),
                    "-c:v", "copy",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
                    "-movflags", "+faststart",
                    str(out_path),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            fade_dur = min(1.5, max(0.3, total_dur * 0.15))
            fade_start = max(0.0, total_dur - fade_dur)
            filter_complex = (
                "[0:a]aformat=sample_rates=48000:channel_layouts=stereo[a0];"
                f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,"
                f"atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,"
                f"volume=0.25,afade=t=out:st={fade_start:.3f}:d={fade_dur:.3f}[m0];"
                "[a0][m0]amix=inputs=2:duration=first:dropout_transition=2,"
                "loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
            )
            subprocess.run(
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
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

    print(f"OK [concat_clips]: {len(clips)} clips -> {out_path} ({width}x{height} @ {fps}fps)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Une clips .mp4 en 9:16 normalizado y audio -14 LUFS.")
    parser.add_argument("--clips", type=Path, nargs="+", required=True, help="Lista ordenada de clips .mp4.")
    parser.add_argument("--out", type=Path, required=True, help="Ruta del video final .mp4.")
    parser.add_argument("--music", type=Path, default=None, help="Música de fondo opcional.")
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    args = parser.parse_args()

    concat_clips(
        clips=args.clips,
        out_path=args.out,
        music_path=args.music,
        width=args.width,
        height=args.height,
        fps=args.fps,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

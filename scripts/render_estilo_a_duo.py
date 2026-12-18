#!/usr/bin/env python3
"""Pipeline ejecutable Estilo A — Dúo Animado con Imágenes IA + Lip-Sync.

Genera un video vertical 9:16 (1080x1920 @ 30fps) de diálogo entre dos personajes
(TÚ + IA) usando sprites PNG con transparencia (generados con Nano Banana / Flux /
Imagen y recortados con `prep_puppets.py`), 2 voces distintas (`edge-tts` o `--mock-tts`),
lip-sync por Rhubarb (si está instalado) o envolvente RMS, rebote del robot IA,
tarjeta HUD superior, subtítulos karaoke por hablante, música lo-fi y `qc_check.py`.

Uso:
    python3 scripts/render_estilo_a_duo.py \
      --dialogue examples/demo_estilo_a_duo/dialogue.json \
      --out-dir ./duo_out

    # Prueba offline sin internet:
    python3 scripts/render_estilo_a_duo.py \
      --dialogue examples/demo_estilo_a_duo/dialogue.json \
      --out-dir ./duo_demo --mock-tts --width 540 --height 960 --fps 24
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
DEFAULT_SPRITES_DIR = REPO_ROOT / "templates" / "estilo-a-duo" / "sprites"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from _common import (  # noqa: E402
    append_history_entry,
    check_duplicate,
    load_history,
    run_ffmpeg,
    slugify,
)


def _find_bold_font(custom_font: str | None = None) -> str | None:
    if custom_font and Path(custom_font).exists():
        return custom_font
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            return p
    return None


def _load_font(font_path: str | None, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if font_path:
        try:
            return ImageFont.truetype(font_path, max(10, int(size)))
        except OSError:
            pass
    return ImageFont.load_default()


def validate_dialogue(data: dict) -> list[str]:
    errs: list[str] = []
    lines = data.get("lines")
    if not isinstance(lines, list) or len(lines) == 0:
        errs.append("'lines' debe ser una lista no vacía de turnos de diálogo.")
    else:
        for i, ln in enumerate(lines):
            if not isinstance(ln, dict):
                errs.append(f"lines[{i}] debe ser un objeto JSON.")
                continue
            if not str(ln.get("speaker", "")).strip():
                errs.append(f"lines[{i}] requiere 'speaker'.")
            if not str(ln.get("text", "")).strip():
                errs.append(f"lines[{i}] requiere 'text'.")
    dur = data.get("target_duration_sec", 30)
    if not isinstance(dur, (int, float)) or not math.isfinite(dur) or dur <= 0 or dur > 180:
        errs.append("'target_duration_sec' debe ser un número entre 1 y 180.")
    return errs


def _probe_duration(path: Path) -> float:
    proc = run_ffmpeg(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "csv=p=0",
            str(path),
        ],
        context="ffprobe duration",
    )
    return float(proc.stdout.strip())


async def _synth_line_edge_tts(
    text: str, voice: str, rate: str, mp3_out: Path, cursor: float
) -> list[dict]:
    import edge_tts

    comm = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    words: list[dict] = []
    audio_chunks = 0
    with mp3_out.open("wb") as f:
        async for ch in comm.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
                audio_chunks += 1
            elif ch["type"] == "WordBoundary":
                words.append(
                    {
                        "t": ch["text"],
                        "s": round(cursor + ch["offset"] / 1e7, 3),
                        "e": round(cursor + (ch["offset"] + ch["duration"]) / 1e7, 3),
                    }
                )
    if audio_chunks == 0 or not mp3_out.exists() or mp3_out.stat().st_size < 100:
        raise RuntimeError(f"edge-tts no produjo audio válido para: {text!r}")
    if not words:
        raise RuntimeError(f"edge-tts devolvió 0 palabras (WordBoundary) para: {text!r}")
    return words


def _synth_line_mock(
    text: str, is_ai: bool, wav_out: Path, cursor: float
) -> tuple[list[dict], float]:
    tokens = [tok for tok in text.split() if tok.strip()]
    dur = max(1.0, len(tokens) * 0.28)
    freq = 330 if is_ai else 220
    # Modulación tipo sílabas para que la envolvente RMS y lip-sync tengan ritmo real
    expr = f"0.35*sin(2*PI*{freq}*t)*(0.55+0.45*sin(2*PI*5.5*t))"
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"aevalsrc='{expr}':s=48000:d={dur:.3f}",
            "-ar",
            "48000",
            "-ac",
            "2",
            str(wav_out),
        ],
        context="mock duo line",
    )
    step = dur / max(1, len(tokens))
    words = []
    for idx, tok in enumerate(tokens):
        ws = cursor + idx * step
        we = cursor + (idx + 1) * step * 0.92
        words.append({"t": tok, "s": round(ws, 3), "e": round(we, 3)})
    return words, dur


def build_audio_and_timeline(
    dialogue: dict,
    audio_dir: Path,
    *,
    mock_tts: bool = False,
    music_path: Path | None = None,
) -> tuple[Path, dict]:
    audio_dir.mkdir(parents=True, exist_ok=True)
    human_name = str(dialogue.get("human_name", "TÚ")).strip()
    human_voice = str(dialogue.get("human_voice", "es-MX-JorgeNeural")).strip()
    ai_voice = str(dialogue.get("ai_voice", "es-ES-AlvaroNeural")).strip()

    timeline_lines: list[dict] = []
    wav_parts: list[Path] = []
    cursor = 0.25

    open_sil = audio_dir / "sil_open.wav"
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=48000:cl=stereo",
            "-t",
            f"{cursor:.3f}",
            str(open_sil),
        ],
        context="opening silence",
    )
    wav_parts.append(open_sil)

    for idx, item in enumerate(dialogue["lines"]):
        speaker = str(item["speaker"]).strip()
        is_human = speaker.upper() == human_name.upper() or speaker.upper() in {"TÚ", "TU", "HUMANO", "HUMAN"}
        voice = str(item.get("voice") or (human_voice if is_human else ai_voice))
        rate = str(item.get("rate", "+10%"))
        text = str(item["text"]).strip()

        wav_out = audio_dir / f"line_{idx}.wav"
        if mock_tts:
            words, dur = _synth_line_mock(text, is_ai=not is_human, wav_out=wav_out, cursor=cursor)
        else:
            mp3_out = audio_dir / f"line_{idx}.mp3"
            words = asyncio.run(_synth_line_edge_tts(text, voice, rate, mp3_out, cursor))
            af = (
                "aresample=48000"
                if is_human
                else "aresample=48000,asetrate=48000*1.05,aresample=48000,atempo=1/1.05"
            )
            run_ffmpeg(
                [
                    "ffmpeg",
                    "-y",
                    "-loglevel",
                    "error",
                    "-i",
                    str(mp3_out),
                    "-af",
                    af,
                    "-ar",
                    "48000",
                    "-ac",
                    "2",
                    str(wav_out),
                ],
                context=f"convert line {idx}",
            )
            dur = _probe_duration(wav_out)

        timeline_lines.append(
            {
                "idx": idx,
                "speaker": speaker,
                "is_human": is_human,
                "pose": str(item.get("pose", "idle")).strip().lower(),
                "camera": str(item.get("camera", "human" if is_human else "ai")).strip().lower(),
                "hud": str(item.get("hud", "")).strip(),
                "hud_theme": str(item.get("hud_theme", "default")).strip().lower(),
                "text": text,
                "start": round(cursor, 3),
                "end": round(cursor + dur, 3),
                "words": words,
            }
        )
        wav_parts.append(wav_out)
        cursor += dur

        gap = 0.22 if idx < len(dialogue["lines"]) - 1 else 0.75
        sil = audio_dir / f"sil_{idx}.wav"
        run_ffmpeg(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=48000:cl=stereo",
                "-t",
                f"{gap:.3f}",
                str(sil),
            ],
            context=f"gap silence {idx}",
        )
        wav_parts.append(sil)
        cursor += gap

    concat_txt = audio_dir / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.resolve()}'" for p in wav_parts) + "\n", encoding="utf-8")
    voice_all = audio_dir / "voice_all.wav"
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_txt),
            "-c",
            "copy",
            str(voice_all),
        ],
        context="concat duo voice",
    )

    bgm = audio_dir / "bgm.wav"
    fade_start = max(0.2, cursor - 1.0)
    if music_path and music_path.exists():
        run_ffmpeg(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-stream_loop",
                "-1",
                "-i",
                str(music_path),
                "-t",
                f"{cursor:.3f}",
                "-af",
                f"volume=-22dB,afade=t=in:st=0:d=0.6,afade=t=out:st={fade_start:.3f}:d=1.0",
                "-ar",
                "48000",
                "-ac",
                "2",
                str(bgm),
            ],
            context="prepare custom music",
        )
    else:
        run_ffmpeg(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                f"aevalsrc='0.14*sin(2*PI*130.81*t)+0.10*sin(2*PI*196.00*t)+0.08*sin(2*PI*246.94*t)*(0.5+0.5*sin(2*PI*1.5*t))+0.05*sin(2*PI*329.63*t)*(0.5+0.5*sin(2*PI*0.5*t))':s=48000:d={cursor:.3f}",
                "-af",
                f"lowpass=f=700,volume=-25dB,afade=t=in:st=0:d=0.6,afade=t=out:st={fade_start:.3f}:d=1.0",
                "-ar",
                "48000",
                "-ac",
                "2",
                str(bgm),
            ],
            context="synth lo-fi bgm",
        )

    master = audio_dir / "master.wav"
    run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(voice_all),
            "-i",
            str(bgm),
            "-filter_complex",
            "[0:a][1:a]amix=inputs=2:duration=first:dropout_transition=2,loudnorm=I=-14:TP=-1.5:LRA=11[out]",
            "-map",
            "[out]",
            "-ar",
            "48000",
            "-ac",
            "2",
            str(master),
        ],
        context="master loudnorm",
    )

    timeline = {"dur": round(cursor, 3), "lines": timeline_lines}
    return master, timeline


def build_lipsync_motion(
    timeline: dict,
    audio_dir: Path,
    *,
    fps: int = 30,
    rhubarb_bin: str | None = None,
) -> dict:
    dur = float(timeline["dur"])
    n_frames = int(math.ceil(dur * fps)) + 2
    human_viseme = ["X"] * n_frames
    human_energy = [0.0] * n_frames
    ai_energy = [0.0] * n_frames

    rh_exe = rhubarb_bin or shutil.which("rhubarb")

    for line in timeline["lines"]:
        idx = line["idx"]
        wav_path = audio_dir / f"line_{idx}.wav"
        start_s = float(line["start"])
        is_human = bool(line["is_human"])

        # 1. RMS energy per frame
        with wave.open(str(wav_path), "rb") as wf:
            sr = wf.getframerate()
            ch = wf.getnchannels()
            raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32)
            if ch > 1:
                raw = raw.reshape(-1, ch).mean(axis=1)
            raw /= 32768.0

        step = sr / float(fps)
        line_n = int(len(raw) / step)
        rms_vals = []
        for k in range(line_n):
            seg = raw[int(k * step) : int((k + 1) * step)]
            rms_vals.append(float(np.sqrt(np.mean(seg * seg))) if len(seg) else 0.0)
        mx = max(rms_vals) if rms_vals else 1.0
        for k, v in enumerate(rms_vals):
            f = int(round(start_s * fps)) + k
            if 0 <= f < n_frames:
                norm = round(min(1.0, v / max(0.05, mx * 0.75)), 3)
                if is_human:
                    human_energy[f] = norm
                else:
                    ai_energy[f] = norm

        # 2. Visemes via Rhubarb (if installed) or RMS energy thresholds
        used_rhubarb = False
        if is_human and rh_exe and Path(rh_exe).exists():
            rh_json = audio_dir / f"line_{idx}_rhubarb.json"
            proc = subprocess.run(
                [rh_exe, "-f", "json", "-r", "phonetic", "-o", str(rh_json), str(wav_path)],
                capture_output=True,
                check=False,
            )
            if proc.returncode == 0 and rh_json.exists():
                cues = json.loads(rh_json.read_text(encoding="utf-8")).get("mouthCues", [])
                for cue in cues:
                    f0 = max(0, int(round((start_s + cue["start"]) * fps)))
                    f1 = min(n_frames, int(round((start_s + cue["end"]) * fps)))
                    for f in range(f0, f1):
                        human_viseme[f] = cue["value"]
                used_rhubarb = True

        if is_human and not used_rhubarb:
            for k in range(line_n):
                f = int(round(start_s * fps)) + k
                if 0 <= f < n_frames:
                    e = human_energy[f]
                    if e < 0.14:
                        human_viseme[f] = "X"
                    elif e < 0.35:
                        human_viseme[f] = "B"
                    elif e < 0.62:
                        human_viseme[f] = "C"
                    elif e < 0.82:
                        human_viseme[f] = "E"
                    else:
                        human_viseme[f] = "D"

    return {
        "fps": fps,
        "dur": dur,
        "human_viseme": human_viseme,
        "human_energy": human_energy,
        "claude_energy": ai_energy,
    }


def _cover_crop(im: Image.Image, target_w: int, target_h: int) -> Image.Image:
    sw, sh = im.size
    scale = max(target_w / sw, target_h / sh)
    nw, nh = int(round(sw * scale)), int(round(sh * scale))
    resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = (nw - target_w) // 2
    y0 = (nh - target_h) // 2
    return resized.crop((x0, y0, x0 + target_w, y0 + target_h))


def _load_sprites(sprites_dir: Path, width: int, height: int) -> dict[str, Image.Image]:
    bg_path = sprites_dir / "bg_desk.jpg"
    if not bg_path.exists():
        bg_path = sprites_dir / "bg_desk.png"
    if bg_path.exists():
        bg = _cover_crop(Image.open(bg_path).convert("RGB"), width, height)
    else:
        bg = Image.new("RGB", (width, height), (18, 24, 42))

    def _open_rgba(candidates: list[str], fallback_color: tuple[int, int, int, int]) -> Image.Image:
        for name in candidates:
            p = sprites_dir / name
            if p.exists():
                return Image.open(p).convert("RGBA")
        im = Image.new("RGBA", (320, 420), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([30, 30, 290, 390], radius=48, fill=fallback_color)
        return im

    human_idle = _open_rgba(["human_idle_nomouth.png", "human_idle.png"], (58, 72, 110, 255))
    human_shock = _open_rgba(["human_shock_nomouth.png", "human_shock.png", "human_idle_nomouth.png"], (110, 58, 72, 255))
    human_laugh = _open_rgba(["human_laugh.png", "human_idle.png"], (72, 110, 88, 255))
    ai_sprite = _open_rgba(["claude.png", "ai.png", "robot.png"], (220, 128, 92, 255))

    return {
        "bg": bg,
        "human_idle": human_idle,
        "human_shock": human_shock,
        "human_laugh": human_laugh,
        "ai": ai_sprite,
        "has_nomouth": (sprites_dir / "human_idle_nomouth.png").exists(),  # type: ignore[dict-item]
    }


def _draw_mouth_viseme(
    draw: ImageDraw.ImageDraw, cx: float, cy: float, w: float, h: float, viseme: str, shocked: bool
) -> None:
    stroke = (110, 53, 38, 255)
    cavity = (74, 24, 22, 255)
    tongue = (226, 116, 106, 255)
    teeth = (255, 253, 249, 255)
    lw = max(2, int(round(w * 0.08)))

    if viseme in {"X", "A"}:
        if shocked:
            draw.arc([cx - w * 0.35, cy, cx + w * 0.35, cy + h * 0.7], 200, 340, fill=stroke, width=lw)
        else:
            draw.arc([cx - w * 0.38, cy - h * 0.3, cx + w * 0.38, cy + h * 0.35], 15, 165, fill=stroke, width=lw)
        return

    if viseme in {"B", "G"}:
        box = [cx - w * 0.38, cy - h * 0.22, cx + w * 0.38, cy + h * 0.22]
        draw.rounded_rectangle(box, radius=max(2, int(h * 0.2)), fill=cavity, outline=stroke, width=lw)
        draw.rectangle([cx - w * 0.30, cy - h * 0.16, cx + w * 0.30, cy - h * 0.02], fill=teeth)
        return

    if viseme in {"C", "H"}:
        box = [cx - w * 0.42, cy - h * 0.32, cx + w * 0.42, cy + h * 0.38]
        draw.rounded_rectangle(box, radius=max(3, int(h * 0.3)), fill=cavity, outline=stroke, width=lw)
        draw.rectangle([cx - w * 0.32, cy - h * 0.26, cx + w * 0.32, cy - h * 0.08], fill=teeth)
        draw.ellipse([cx - w * 0.24, cy + h * 0.08, cx + w * 0.24, cy + h * 0.34], fill=tongue)
        return

    if viseme == "D":
        box = [cx - w * 0.46, cy - h * 0.42, cx + w * 0.46, cy + h * 0.50]
        draw.rounded_rectangle(box, radius=max(4, int(h * 0.35)), fill=cavity, outline=stroke, width=lw)
        draw.rectangle([cx - w * 0.34, cy - h * 0.36, cx + w * 0.34, cy - h * 0.14], fill=teeth)
        draw.ellipse([cx - w * 0.28, cy + h * 0.14, cx + w * 0.28, cy + h * 0.44], fill=tongue)
        return

    # E / F rounded O / OO
    rx = w * (0.28 if viseme == "E" else 0.20)
    ry = h * (0.42 if viseme == "E" else 0.30)
    draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=cavity, outline=stroke, width=lw)
    draw.ellipse([cx - rx * 0.6, cy + ry * 0.15, cx + rx * 0.6, cy + ry * 0.85], fill=tongue)


def _build_caption_chunks(lines: list[dict], chunk_size: int = 4) -> list[dict]:
    chunks: list[dict] = []
    for ln in lines:
        ws = ln.get("words", [])
        for i in range(0, len(ws), chunk_size):
            sl = ws[i : i + chunk_size]
            if not sl:
                continue
            next_s = ws[i + chunk_size]["s"] if i + chunk_size < len(ws) else ln["end"] + 0.15
            chunks.append(
                {
                    "speaker": ln["speaker"],
                    "is_human": ln["is_human"],
                    "start": max(0.0, sl[0]["s"] - 0.04),
                    "end": min(next_s, sl[-1]["e"] + 0.22),
                    "words": sl,
                }
            )
    return chunks


def render_duo_video(
    timeline: dict,
    motion: dict,
    master_wav: Path,
    sprites_dir: Path,
    out_mp4: Path,
    *,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    font_path: str | None = None,
) -> None:
    sprites = _load_sprites(sprites_dir, width, height)
    bg_base: Image.Image = sprites["bg"]  # type: ignore[assignment]
    has_nomouth = bool(sprites["has_nomouth"])

    bold_font_path = _find_bold_font(font_path)
    cap_font = _load_font(bold_font_path, int(width * 0.062))
    hud_font = _load_font(bold_font_path, int(width * 0.028))
    tag_font = _load_font(bold_font_path, int(width * 0.026))

    lines = timeline["lines"]
    chunks = _build_caption_chunks(lines, chunk_size=4)
    dur = float(timeline["dur"])
    n_frames = max(1, int(round(dur * fps)))

    human_viseme = motion["human_viseme"]
    human_energy = motion["human_energy"]
    ai_energy = motion["claude_energy"]

    # Pre-scale sprites to working sizes (relative to canvas width)
    human_target_h = int(height * 0.44)
    ai_target_h = int(height * 0.25)

    def _fit_h(im: Image.Image, th: int) -> Image.Image:
        sc = th / max(1, im.height)
        return im.resize((max(1, int(im.width * sc)), th), Image.Resampling.LANCZOS)

    sp_human = {
        "idle": _fit_h(sprites["human_idle"], human_target_h),  # type: ignore[arg-type]
        "shock": _fit_h(sprites["human_shock"], human_target_h),  # type: ignore[arg-type]
        "laugh": _fit_h(sprites["human_laugh"], human_target_h),  # type: ignore[arg-type]
    }
    sp_ai = _fit_h(sprites["ai"], ai_target_h)  # type: ignore[arg-type]

    hud_themes = {
        "default": ((20, 26, 46, 225), (96, 165, 250, 255), (241, 245, 249, 255)),
        "warn": ((34, 22, 48, 230), (232, 141, 103, 255), (255, 228, 214, 255)),
        "alert": ((128, 16, 16, 235), (239, 68, 68, 255), (255, 255, 255, 255)),
        "success": ((14, 58, 38, 235), (74, 222, 128, 255), (240, 253, 244, 255)),
    }

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    ff_cmd = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{width}x{height}",
        "-r",
        str(fps),
        "-i",
        "-",
        "-i",
        str(master_wav),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-shortest",
        "-movflags",
        "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        for f in range(n_frames):
            t = f / float(fps)
            active = lines[0]
            for ln in lines:
                if t >= ln["start"] - 0.12:
                    active = ln

            f_idx = min(len(human_viseme) - 1, f)
            viseme = human_viseme[f_idx]
            h_e = human_energy[f_idx]
            a_e = ai_energy[f_idx]
            human_speaking = active["is_human"] and (active["start"] - 0.05 <= t <= active["end"] + 0.08)
            ai_speaking = (not active["is_human"]) and (active["start"] - 0.05 <= t <= active["end"] + 0.08)

            # Subtle push-in zoom on background
            zoom = 1.0 + 0.045 * (t / max(1.0, dur))
            zw, zh = int(width * zoom), int(height * zoom)
            bg_z = bg_base.resize((zw, zh), Image.Resampling.BILINEAR)
            bx = (zw - width) // 2
            by = (zh - height) // 2
            canvas = bg_z.crop((bx, by, bx + width, by + height)).convert("RGBA")

            # Human puppet (left side)
            pose = active["pose"] if active["pose"] in sp_human else "idle"
            h_img = sp_human[pose]
            h_scale = 1.04 if human_speaking else 0.98
            hw = int(h_img.width * h_scale)
            hh = int(h_img.height * h_scale)
            h_draw_img = h_img.resize((hw, hh), Image.Resampling.BILINEAR) if h_scale != 1.0 else h_img
            h_bob = int(math.sin(t * 2.8) * height * 0.004 - h_e * height * 0.008)
            hx = int(width * 0.03)
            hy = int(height * 0.48) + h_bob
            canvas.alpha_composite(h_draw_img, (hx, hy))

            # Draw Rhubarb/RMS mouth viseme over nomouth human sprite (unless laughing)
            if has_nomouth and pose != "laugh":
                overlay_draw = ImageDraw.Draw(canvas)
                mx_pct = 0.500 if pose == "shock" else 0.445
                my_pct = 0.352 if pose == "shock" else 0.342
                _draw_mouth_viseme(
                    overlay_draw,
                    hx + hw * mx_pct,
                    hy + hh * my_pct,
                    hw * 0.16,
                    hh * 0.065,
                    viseme,
                    shocked=(pose == "shock"),
                )

            # AI mascot puppet (right side, squash & stretch hop synced to voice)
            a_sx = 1.0 + a_e * 0.05
            a_sy = 1.0 - a_e * 0.04 + (0.04 if ai_speaking else 0.0)
            aw = int(sp_ai.width * a_sx)
            ah = int(sp_ai.height * a_sy)
            a_draw_img = sp_ai.resize((aw, ah), Image.Resampling.BILINEAR)
            a_hop = int(math.sin(t * 3.4) * height * 0.006 - a_e * height * 0.022)
            ax = int(width * 0.96) - aw
            ay = int(height * 0.62) + a_hop
            canvas.alpha_composite(a_draw_img, (ax, ay))

            draw = ImageDraw.Draw(canvas)

            # Top HUD pill
            hud_text = active.get("hud") or ""
            if hud_text:
                bg_c, bd_c, tx_c = hud_themes.get(active.get("hud_theme", "default"), hud_themes["default"])
                tb = draw.textbbox((0, 0), hud_text, font=hud_font)
                tw, th = tb[2] - tb[0], tb[3] - tb[1]
                pad_x, pad_y = int(width * 0.035), int(height * 0.011)
                pw = min(int(width * 0.90), tw + pad_x * 2)
                ph = th + pad_y * 2
                px = (width - pw) // 2
                py = int(height * 0.085)
                draw.rounded_rectangle([px, py, px + pw, py + ph], radius=ph // 2, fill=bg_c, outline=bd_c, width=max(2, width // 360))
                draw.text((px + (pw - tw) // 2, py + pad_y - tb[1]), hud_text, font=hud_font, fill=tx_c)

            # Karaoke captions (bottom safe zone)
            active_chunk = None
            for ch in chunks:
                if ch["start"] <= t <= ch["end"]:
                    active_chunk = ch
                    break

            if active_chunk:
                sp_label = active_chunk["speaker"].upper()
                sp_color = (255, 255, 255, 255) if active_chunk["is_human"] else (56, 189, 248, 255)
                tag_bg = (30, 41, 59, 220) if active_chunk["is_human"] else (12, 74, 110, 230)

                # Speaker pill above caption
                lb = draw.textbbox((0, 0), sp_label, font=tag_font)
                lw_t, lh_t = lb[2] - lb[0], lb[3] - lb[1]
                lpx, lpy = int(width * 0.025), int(height * 0.006)
                tag_w = lw_t + lpx * 2
                tag_h = lh_t + lpy * 2
                tag_x = (width - tag_w) // 2
                tag_y = int(height * 0.785)
                draw.rounded_rectangle([tag_x, tag_y, tag_x + tag_w, tag_y + tag_h], radius=tag_h // 2, fill=tag_bg, outline=sp_color, width=2)
                draw.text((tag_x + lpx, tag_y + lpy - lb[1]), sp_label, font=tag_font, fill=sp_color)

                # Render words wrapped into up to 2 lines
                words = active_chunk["words"]
                space_w = int(width * 0.018)
                max_line_w = int(width * 0.86)
                word_lines: list[list[dict]] = [[]]
                cur_w = 0
                for w_item in words:
                    wt = w_item["t"]
                    wb = draw.textbbox((0, 0), wt, font=cap_font)
                    ww = wb[2] - wb[0]
                    if word_lines[-1] and cur_w + space_w + ww > max_line_w:
                        word_lines.append([w_item])
                        cur_w = ww
                    else:
                        word_lines[-1].append(w_item)
                        cur_w += (space_w if len(word_lines[-1]) > 1 else 0) + ww

                cap_y = int(height * 0.825)
                line_step = int(width * 0.078)
                stroke_w = max(2, int(width * 0.006))
                for w_row in word_lines:
                    row_widths = [draw.textbbox((0, 0), w["t"], font=cap_font)[2] - draw.textbbox((0, 0), w["t"], font=cap_font)[0] for w in w_row]
                    total_row_w = sum(row_widths) + space_w * max(0, len(w_row) - 1)
                    cx = (width - total_row_w) // 2
                    for w_item, ww in zip(w_row, row_widths):
                        spoken = t >= w_item["s"]
                        current = w_item["s"] <= t <= w_item["e"] + 0.06
                        if current:
                            fill = (250, 204, 21, 255) if active_chunk["is_human"] else (125, 211, 252, 255)
                        elif spoken:
                            fill = sp_color
                        else:
                            fill = (203, 213, 225, 190)
                        draw.text(
                            (cx, cap_y),
                            w_item["t"],
                            font=cap_font,
                            fill=fill,
                            stroke_width=stroke_w,
                            stroke_fill=(8, 12, 24, 255),
                        )
                        cx += ww + space_w
                    cap_y += line_step

            proc.stdin.write(canvas.convert("RGB").tobytes())
    finally:
        proc.stdin.close()
        stderr = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"ffmpeg render Estilo A falló (rc={rc}):\n{stderr[-1200:]}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Pipeline ejecutable Estilo A — Dúo Animado con Imágenes IA + Lip-Sync.")
    parser.add_argument("--dialogue", required=True, type=Path, help="Ruta a dialogue.json")
    parser.add_argument("--out-dir", required=True, type=Path, help="Directorio de salida")
    parser.add_argument(
        "--sprites-dir",
        type=Path,
        default=DEFAULT_SPRITES_DIR,
        help="Carpeta con bg_desk.jpg + claude.png + human_*.png (default: templates/estilo-a-duo/sprites)",
    )
    parser.add_argument("--music", type=Path, default=None, help="Música de fondo opcional (si se omite usa synth lo-fi)")
    parser.add_argument("--history", type=Path, default=None, help="Historial anti-repetición (.video-viral/history.json)")
    parser.add_argument("--allow-duplicate", action="store_true", help="Permite repetir título en history.json")
    parser.add_argument("--mock-tts", action="store_true", help="Audio sintético offline sin internet")
    parser.add_argument("--rhubarb", default=None, help="Ruta opcional al binario rhubarb para lip-sync fonético")
    parser.add_argument("--width", type=int, default=1080)
    parser.add_argument("--height", type=int, default=1920)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--font", default=None, help="Ruta a fuente .ttf bold personalizada")
    parser.add_argument("--skip-qc", action="store_true", help="Omite qc_check.py al final")
    args = parser.parse_args()

    dialogue = json.loads(args.dialogue.read_text(encoding="utf-8"))
    errs = validate_dialogue(dialogue)
    if errs:
        print("ERROR validando dialogue.json:\n- " + "\n- ".join(errs), file=sys.stderr)
        return 1

    title = str(dialogue.get("title", args.dialogue.stem)).strip()
    slug = slugify(title)

    history = None
    if args.history:
        history = load_history(args.history)
        dup = check_duplicate(history, title, slug)
        if dup and not args.allow_duplicate:
            print(
                f"ERROR: '{title}' ya existe en {args.history} ({dup.get('id')}). Usa --allow-duplicate para continuar.",
                file=sys.stderr,
            )
            return 1

    out_dir = args.out_dir
    audio_dir = out_dir / "audio"
    out_dir.mkdir(parents=True, exist_ok=True)

    master_wav, timeline = build_audio_and_timeline(
        dialogue, audio_dir, mock_tts=args.mock_tts, music_path=args.music
    )
    motion = build_lipsync_motion(timeline, audio_dir, fps=args.fps, rhubarb_bin=args.rhubarb)

    (out_dir / "duo_timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "duo_motion.json").write_text(json.dumps(motion), encoding="utf-8")

    final_mp4 = out_dir / "final.mp4"
    render_duo_video(
        timeline,
        motion,
        master_wav,
        args.sprites_dir,
        final_mp4,
        width=args.width,
        height=args.height,
        fps=args.fps,
        font_path=args.font,
    )
    print(f"OK video Estilo A Dúo: {final_mp4} ({timeline['dur']:.2f}s)")

    if not args.skip_qc:
        qc_report = out_dir / "05_qc_report.json"
        qc_dir = out_dir / "qc"
        qc_proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPTS_DIR / "qc_check.py"),
                "--video",
                str(final_mp4),
                "--qc-dir",
                str(qc_dir),
                "--report",
                str(qc_report),
                "--width",
                str(args.width),
                "--height",
                str(args.height),
                "--fps",
                str(args.fps),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if qc_proc.returncode != 0:
            print(qc_proc.stdout)
            print(qc_proc.stderr, file=sys.stderr)
            return qc_proc.returncode

        if args.history and history is not None:
            entry = append_history_entry(
                args.history,
                history,
                title=title,
                slug=slug,
                style="A",
                duration_sec=float(timeline["dur"]),
                video_path=final_mp4,
            )
            print(f"OK registrado en historial: {entry['id']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
